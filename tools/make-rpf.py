"""Create an open RPF9 transport archive + .names for the server pack builder.

This is an interchange profile, not a game installation or a retail archive.
"""
import argparse
import os
from pathlib import Path
import runpy
import struct
import tempfile
import zlib

tools = runpy.run_path(str(Path(__file__).with_name("pack-resources.py")))
rpf9 = tools["rpf9"]


def create(folder, target):
    folder = tools["ordinary"](folder).resolve(strict=True)
    names = Path(str(target) + ".names")
    if target.suffix.lower() != ".rpf" or target.exists() or names.exists() or target.resolve().is_relative_to(folder):
        raise ValueError("use a new .rpf outside the input directory")
    items = []
    hashes = set()
    for part in (folder, folder / "addon"):
        if not part.exists():
            continue
        for path in sorted(tools["ordinary"](part).iterdir()):
            tools["ordinary"](path)
            if path == folder / "addon" and path.is_dir():
                continue
            name = path.relative_to(folder).as_posix()
            if (not path.is_file() or path.suffix[1:].lower() not in tools["STREAM"]
                    or not tools["PATH"].fullmatch(name) or ".." in name or len(path.name) > 96
                    or tools["RESERVED"].match(path.name)):
                raise ValueError(f"unsupported input: {name}")
            key = rpf9.name_hash(path.name)
            size = path.stat().st_size
            if key in hashes or len(items) >= rpf9.MAX_ENTRIES or not 0 < size <= rpf9.MAX_MEMBER:
                raise ValueError(f"duplicate hash or size limit: {name}")
            hashes.add(key)
            items.append((name, key, size))
    n = len(items)
    if not n or sum(i[2] for i in items) > rpf9.MAX_ARCHIVE:
        raise ValueError("empty or oversized input")
    start = (((112 + 4*n + 7) & ~7) + 28*n + 15) & ~15
    header = bytearray(start)
    struct.pack_into("<4sII", header, 0, b"9FPR", start, start)
    struct.pack_into("<HHI", header, 32, 2, 0, n)
    header[44] = 2
    struct.pack_into("<QIIH", header, 64, rpf9.FILES, n, 0, 24)
    struct.pack_into("<QIIH", header, 88, rpf9.NAMES, n, n*24, 4)
    base = (112 + 4*n + 7) & ~7
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        tmpfile = Path(tmp)/target.name
        with tmpfile.open("wb") as dst:
            dst.write(header)
            for i, (name, key, size) in enumerate(items):
                struct.pack_into("<HH", header, 112 + i*4, i, i)
                struct.pack_into("<I", header, base + n*24 + i*4, key)
                pos = dst.tell()
                with (folder/name).open("rb") as src:
                    while chunk := src.read(65536):
                        dst.write(zlib.compress(chunk))
                    if src.tell() != size:
                        raise ValueError("file changed while reading")
                    if (dst.tell()-pos+15)//16 >= (size+15)//16:
                        dst.seek(pos)
                        dst.truncate()
                        src.seek(0)
                        while chunk := src.read(65536):
                            dst.write(chunk)
                        if src.tell() != size:
                            raise ValueError("file changed while reading")
                dst.write(bytes(-dst.tell() % 16))
                if dst.tell() > rpf9.MAX_ARCHIVE:
                    raise ValueError("archive too large")
                struct.pack_into("<QQQ", header, base + 24*i, pos//16, (dst.tell()-pos)//16, size)
            dst.seek(0)
            dst.write(header)
        side = Path(tmp)/names.name
        side.write_text("".join(name+"\n" for name, _, _ in items), "ascii", newline="\n")
        # Commit the archive last; unsupported names or incomplete inputs fail the pack build.
        os.replace(side, names)
        os.replace(tmpfile, target)
    print(f"{n} public files: {target} + {names.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        create(args.folder, args.out)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
