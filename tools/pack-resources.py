"""Build a static HTTPS origin for the launcher from public files only."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import tomllib
import zlib

# Also work in Python isolated mode, in the standalone SDK.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rpf9
import vehicle_content

STREAM = set("zft ztd zdr zdd zbn ztyp zmap zmt zdatb zcd zkit".split())
PUBLIC = set("lua js html css json pack lib png jpg webp svg woff2 ttf mp3 ogg wav obj btex rgba".split())
NAME = re.compile(r"[a-zA-Z0-9_-]{1,64}")
PATH = re.compile(r"(?:[a-zA-Z0-9_-][a-zA-Z0-9_.-]*/)*[a-zA-Z0-9_-][a-zA-Z0-9_.-]*")
RESERVED = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d)\.", re.I)
LIST = "vehiclecontent.zmt"


def ordinary(path):
    st = path.lstat()
    if path.is_symlink() or getattr(st, "st_file_attributes", 0) & 1024:
        raise ValueError(f"links are not allowed: {path}")
    return path


def read(path):
    with path.open("rb") as src:
        while chunk := src.read(1 << 20):
            yield chunk


def streams(folder):
    stream = folder / "stream"
    if not stream.exists():
        if stream.is_symlink():
            raise ValueError("broken stream link")
        return
    if not ordinary(stream).is_dir():
        raise ValueError("stream must be a directory")

    def fail(err):
        raise err

    for base, dirs, names in os.walk(stream, onerror=fail, followlinks=False):
        dirs.sort()
        for d in dirs:
            ordinary(Path(base)/d)
        for file in sorted(names):
            p = ordinary(Path(base)/file)
            if not p.is_file():
                raise ValueError(f"invalid stream file: {p}")
            rel = p.relative_to(stream)
            if file.lower().endswith(".rpf.names") and p.with_suffix("").is_file():
                continue
            if p.suffix.lower() == ".rpf":
                for name, size, chunks in rpf9.members(p, ordinary):
                    if rel.parts[0].lower() == "addon" and not name.startswith("addon/"):
                        name = "addon/" + name
                    yield name, size, chunks
            else:
                yield rel.as_posix(), p.stat().st_size, read(p)


class Pack:
    def __init__(self, staging):
        self.staging = staging
        self.entries = {}
        self.mounted = {}
        self.lists = []
        self.total = self.inputs = self.list_bytes = 0

    def add(self, key, size, chunks, stream=False):
        self.inputs += 1
        self.total += size
        if self.inputs > 4096 or self.total > 2 << 30 or size > 256 << 20:
            raise ValueError("input limit exceeded")
        if len(key) > 180 or ".." in key or not PATH.fullmatch(key):
            raise ValueError(f"invalid entry: {key}")
        ext = key.rsplit(".", 1)[-1].lower()
        if ext not in (STREAM if stream else PUBLIC):
            raise ValueError(f"unsupported file: {key}")
        if stream:
            name = key.rsplit("/", 1)[-1].lower()
            if (not size or len(name) > 96 or RESERVED.match(name)
                    or any("." in d for d in key.split("/")[:-1])):
                raise ValueError(f"invalid game file: {key}")
            if name == LIST:
                self.list_bytes += size
                if size > vehicle_content.LIMIT or self.list_bytes > 32 << 20:
                    raise ValueError("vehicle lists too large")
                data = b"".join(chunks)
                if len(data) != size:
                    raise ValueError("vehicle list changed during read")
                self.lists.append((key, data))
                return
            if name in self.mounted:
                raise ValueError(f"conflicting stream name: {self.mounted[name]} and {key}")
            self.mounted[name] = key
        self.store(key, size, chunks, stream)

    def store(self, key, size, chunks, stream):
        if key.lower() in self.entries:
            raise ValueError(f"duplicate entry: {key}")
        digest = hashlib.sha256()
        header = bytearray()
        with tempfile.NamedTemporaryFile(dir=self.staging, delete=False) as tmp:
            for chunk in chunks:
                if tmp.tell() + len(chunk) > size:
                    raise ValueError(f"file grew during read: {key}")
                header.extend(chunk[:4-len(header)])
                digest.update(chunk)
                tmp.write(chunk)
            if tmp.tell() != size:
                raise ValueError(f"file shrank during read: {key}")
        if stream and (header in (b"9FPR", b"RPF7", b"RPF8", b"\x7fELF") or
                       header.startswith((b"MZ", b"PK\x03\x04"))):
            raise ValueError(f"nested archive or executable: {key}")
        sha = digest.hexdigest()
        Path(tmp.name).replace(self.staging/sha)
        self.entries[key.lower()] = dict(path=key, sha256=sha, size=size)

    def finish(self, destination, provider):
        if self.lists:
            key, data = self.lists[0]
            key = key.split("/")[0] + "/stream/" + LIST
            base = vehicle_content.VehicleList(data)
            if len(self.lists) > 1:
                data = base.combine(vehicle_content.VehicleList(b) for _, b in self.lists[1:])
                vehicle_content.VehicleList(data)
            self.store(key, len(data), [data], True)
        files = sorted(self.entries.values(), key=lambda e: e["path"])
        total = sum(e["size"] for e in files)
        manifest = dict(version=1, files=files)
        if provider:
            manifest["accounts"] = provider
        data = json.dumps(manifest, separators=(",", ":")).encode()
        # The client also bounds its tab-separated index.
        if not files or total > 2 << 30 or len(data) > 1 << 20:
            raise ValueError("empty or oversized pack")
        objects = destination / "objects"
        objects.mkdir(exist_ok=True)
        ordinary(objects)
        for obj in self.staging.iterdir():
            obj.chmod(0o644)
            obj.replace(objects / obj.name)
        manifest = self.staging / "manifest.json"
        manifest.write_bytes(data)
        manifest.chmod(0o644)
        manifest.replace(destination / "manifest.json")
        print(f"{len(files)} entries, {total} bytes, manifest {hashlib.sha256(data).hexdigest()}")


def build(folders, destination):
    roots = [ordinary(p).resolve() for p in folders]
    if any(destination.resolve().is_relative_to(p) for p in roots):
        raise ValueError("publish outside the resource directory")
    destination.mkdir(parents=True, exist_ok=True)
    ordinary(destination)
    seen = set()
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        pack = Pack(Path(tmp))
        provider = None
        client_scripts = set()
        for folder in roots:
            manifest = tomllib.loads(ordinary(folder/"resource.toml").read_text("utf-8-sig"))
            name = manifest["name"]
            if not NAME.fullmatch(name) or name.lower() in seen:
                raise ValueError(f"invalid or duplicate resource: {name}")
            seen.add(name.lower())
            settings = folder / "account-provider.toml"
            if settings.exists():
                if provider is not None:
                    raise ValueError("multiple account providers")
                conf = tomllib.loads(ordinary(settings).read_text("utf-8-sig"))
                if not re.fullmatch(r"[a-z0-9.-]+:[0-9]{1,5}", conf["address"]):
                    raise ValueError("expected a canonical server address and resource")
                provider = dict(address=conf["address"], resource=name)
                if "gameplay" in conf:
                    if not NAME.fullmatch(conf["gameplay"]):
                        raise ValueError("invalid account controller name")
                    provider["gameplay"] = conf["gameplay"]
            if any(path.endswith(".lua") for path in manifest.get("client", [])):
                client_scripts.add(name)
            private = {s.lower() for s in manifest.get("server", [])}
            private.add(manifest.get("map", "").lower())
            paths = manifest.get("client", []) + manifest.get("client_files", [])
            for rel in sorted(set(paths)):
                if (".." in rel or not PATH.fullmatch(rel) or rel.lower() in private
                        or rel.lower().startswith(("server/", "stream/"))):
                    raise ValueError(f"invalid or private entry: {rel}")
                path = folder
                for part in rel.split("/"):
                    path = ordinary(path / part)
                if not path.is_file() or not path.resolve().is_relative_to(folder):
                    raise ValueError(f"expected regular file: {path}")
                pack.add(f"{name}/{rel}", path.stat().st_size, read(path))
            if any(p.startswith("stream/") for p in private):
                raise ValueError("private entry inside stream/")
            for rel, size, chunks in streams(folder):
                pack.add(f"{name}/stream/{rel}", size, chunks, True)
        if provider:
            names = {e["path"] for e in pack.entries.values()}
            if ("gameplay" in provider and provider["gameplay"] not in client_scripts) or not all(
                provider["resource"] + "/" + page in names for page in ("auth.html", "shop.html")
            ):
                raise ValueError("incomplete account service integration")
        pack.finish(destination, provider)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("resource", nargs="+", type=Path)
    args = parser.parse_args()
    try:
        build(args.resource, args.out)
    except (OSError, ValueError, KeyError, TypeError, zlib.error) as error:
        parser.error(str(error))
