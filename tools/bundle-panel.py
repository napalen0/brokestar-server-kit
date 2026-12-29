#!/usr/bin/env python3
"""Bundle a local static Brokestar panel without third-party dependencies."""
import argparse
import base64
import html
from html.parser import HTMLParser
from pathlib import Path
import re
import tempfile

LIMIT = 256 * 1024
IMAGES = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg", ".gif": "gif",
          ".webp": "webp", ".avif": "avif"}


def read(path):
    if not path.is_file() or path.stat().st_size > LIMIT:
        raise ValueError(f"missing, not a file, or over 256 KiB: {path}")
    return path.read_bytes()


def script(text):
    if re.search(r"</script|\b(?:import|export|fetch|XMLHttpRequest|WebSocket|Worker)\b", text, re.I):
        raise ValueError("use classic inline-compatible JS without imports or network requests")
    return text


class Panel(HTMLParser):
    def __init__(self, root):
        super().__init__(convert_charrefs=False)
        self.root = root
        self.output = bytearray()
        self.external = False

    def put(self, text):
        self.output.extend(text.encode("utf-8"))
        if len(self.output) > LIMIT:
            raise ValueError("bundle exceeds 256 KiB after embedding assets")

    def local(self, base, ref, extensions):
        if not ref or ref.startswith("/") or re.search(r'[:\\?#%\x00-\x1f]', ref):
            raise ValueError(f"expected a relative local path: {ref!r}")
        path = (base / ref).resolve(strict=True)
        if self.root not in path.parents or path.suffix.lower() not in extensions:
            raise ValueError(f"outside source folder or unsupported type: {ref!r}")
        return path

    def image(self, base, ref):
        if re.fullmatch(r"data:image/(?:png|jpeg|gif|webp|avif);base64,[A-Za-z0-9+/]+=*", ref):
            base64.b64decode(ref.partition(",")[2], validate=True)
            return ref
        path = self.local(base, ref, IMAGES)
        encoded = base64.b64encode(read(path)).decode("ascii")
        return "data:image/" + IMAGES[path.suffix.lower()] + ";base64," + encoded

    def css(self, base, text):
        if re.search(r"</style|@import|image-set\s*\(|\\", text, re.I):
            raise ValueError("unsupported CSS import, escape or image-set")
        used = 0

        def inline(match):
            nonlocal used
            ref = match[1].strip()
            if ref.startswith(("'", '"')) and ref[-1:] == ref[:1]:
                ref = ref[1:-1]
            image = self.image(base, ref)
            used += len(image)
            if used > LIMIT:
                raise ValueError("CSS images exceed 256 KiB")
            return 'url("' + image + '")'
        output, count = re.subn(r"\burl\s*\(([^()]*)\)", inline, text, flags=re.I)
        if count != len(re.findall(r"\burl\s*\(", text, re.I)):
            raise ValueError("unsupported nested CSS url()")
        return output

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if len(a) != len(attrs):
            raise ValueError(f"duplicate attribute on <{tag}>")
        if tag in {"base", "iframe", "embed", "object", "audio", "video", "source", "frame", "svg"} or (
            a.keys() & {"srcset", "srcdoc", "poster", "action", "formaction", "http-equiv", "xlink:href", "background"}
        ):
            raise ValueError(f"unsupported element or resource attribute: <{tag}>")
        if tag == "link":
            if (a.get("rel") or "").lower() != "stylesheet" or a.keys() - {"rel", "href"}:
                raise ValueError("only simple stylesheet links are supported")
            path = self.local(self.root, a.get("href"), {".css"})
            self.put("<style>" + self.css(path.parent, read(path).decode("utf-8-sig")) + "</style>")
            return
        if "href" in a and not (a["href"] or "").startswith("#"):
            raise ValueError("only fragment links are supported")
        if tag == "script":
            if a.keys() - {"src", "type"} or a.get("type", "text/javascript") not in {"text/javascript", "application/javascript"}:
                raise ValueError("expected a classic script without defer/async")
            if "src" in a:
                path = self.local(self.root, a["src"], {".js"})
                self.put("<script>" + script(read(path).decode("utf-8-sig")))
                self.external = True
                return
        if "src" in a:
            if tag != "img":
                raise ValueError(f"unsupported src on <{tag}>")
            a["src"] = self.image(self.root, a["src"] or "")
        if "style" in a:
            a["style"] = self.css(self.root, a["style"] or "")
        if "style" in a or "src" in a:
            fields = "".join(" " + k + ("" if v is None else '="' + html.escape(v) + '"') for k, v in a.items())
            self.put("<" + tag + fields + ">")
        else:
            self.put(self.get_starttag_text())

    def handle_startendtag(self, tag, attrs):
        if tag not in {"img", "link", "input", "br", "hr", "meta", "wbr"}:
            raise ValueError(f"explicit closing tag required: <{tag}>")
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag == "script":
            self.external = False
        self.put(f"</{tag}>")

    def handle_data(self, data):
        if self.external and data.strip():
            raise ValueError("script with src cannot contain inline code")
        if self.cdata_elem == "style":
            data = self.css(self.root, data)
        elif self.cdata_elem == "script":
            data = script(data)
        self.put(data)

    def handle_entityref(self, name): self.put(f"&{name};")
    def handle_charref(self, name): self.put(f"&#{name};")
    def handle_comment(self, text): self.put(f"<!--{text}-->")
    def handle_decl(self, text): self.put(f"<!{text}>")


def bundle(source, output):
    source = source.resolve(strict=True)
    if source.suffix.lower() != ".html" or output.suffix.lower() != ".html":
        raise ValueError("input and output must use .html")
    if output.is_symlink() or (output.exists() and output.samefile(source)):
        raise ValueError("output must be a separate HTML file")
    panel = Panel(source.parent)
    panel.feed(read(source).decode("utf-8-sig"))
    panel.close()
    if panel.cdata_elem or not panel.output.strip() or b"\0" in panel.output:
        raise ValueError("unclosed script/style, empty document or NUL byte")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(panel.output)
            handle.close()
            temp.replace(output)
        finally:
            temp.unlink(missing_ok=True)
    print(f"{output}: {len(panel.output)} / {LIMIT} bytes")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    try:
        bundle(args.source, args.output)
    except (ValueError, OSError, RuntimeError) as error:
        cli.error(str(error))
