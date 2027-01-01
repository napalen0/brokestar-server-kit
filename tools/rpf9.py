"""Read the plain, indexed file subset of RPF9 on the publisher machine only.

No mount, key handling, guessed offsets or filesystem extraction. Archive names
are hashes; the author supplies the public filenames in <archive>.names.
"""
from pathlib import Path
import re
import struct
import zlib

FILES = 0x33F70DFAF2C50989
NAMES = 0xB7076B6245D35FB5
MAX_MEMBER = 256 << 20
MAX_ARCHIVE = 2 << 30
MAX_ENTRIES = 4096
MAX_INDEX = 8 << 20


def name_hash(name):
    h = 0
    for b in name.lower().encode("ascii"):
        h = ((h + b) * 1025) & 0xffffffff
        h ^= h >> 6
    h = (h * 9) & 0xffffffff
    return ((h ^ (h >> 11)) * 32769) & 0xffffffff


def check(ok, why):
    if not ok:
        raise ValueError(why)


def read_names(path, ordinary):
    names = ordinary(Path(str(path) + ".names"))
    check(names.is_file() and names.stat().st_size <= 1 << 20, "invalid .names file")
    mapping = {}
    for line in names.read_text("utf-8-sig").splitlines():
        if not line or line.startswith("#"):
            continue
        check(len(line) <= 102 and re.fullmatch(r"(?:addon/)?[a-zA-Z0-9_-][a-zA-Z0-9_.-]*", line)
              and ".." not in line, "unsafe archive name")
        key = name_hash(line.rsplit("/", 1)[-1])
        check(key not in mapping, "duplicate or ambiguous name hash")
        mapping[key] = line
        check(len(mapping) <= MAX_ENTRIES, "too many archive names")
    return mapping


def directory(src, size):
    head = src.read(64)
    check(len(head) == 64 and head[:4] == b"9FPR", "expected RPF9 (9FPR)")
    start, end, trailer = struct.unpack_from("<III", head, 4)
    sections, block, count, direct, rows = struct.unpack_from("<HIHHI", head, 26)
    width = head[44]
    check(not sections and not block and not head[46] and not trailer,
          "protected or unsupported RPF9: use an open mod export")
    check(64 < end <= start <= min(MAX_INDEX, size) and start % 16 == 0,
          "invalid index bounds")
    check(0 < rows <= MAX_ENTRIES and width in (1, 2, 4) and count == 2 and not direct,
          "only plain file and name columns are supported")
    table = head + src.read(end - 64)
    data = (64 + count * 24 + count * rows * width + 7) & ~7
    check(data <= len(table) == end, "truncated archive index")
    columns = {}
    ranges = []
    for i in range(count):
        kind, length, offset, stride, flags = struct.unpack_from("<QIIHH", table, 64 + i * 24)
        check(kind not in columns and kind in (FILES, NAMES) and not flags and length == rows
              and stride == (24 if kind == FILES else 4), "unsupported RPF9 column")
        address = data + offset
        limit = address + rows * stride
        check(limit <= end and all(limit <= a or b <= address for a, b in ranges),
              "invalid column bounds")
        ranges.append((address, limit))
        indices = []
        for row in range(rows):
            pos = 64 + count * 24 + (row * count + i) * width
            indices.append(int.from_bytes(table[pos:pos + width], "little"))
        check(sorted(indices) == list(range(rows)) and rows < (1 << (width*8)),
              "invalid record references")
        columns[kind] = [address + n * stride for n in indices]

    entries = []
    total = 0
    for rec, name in zip(columns[FILES], columns[NAMES]):
        loc, stored, length = struct.unpack_from("<QQQ", table, rec)
        check(loc >> 40 == 0, "unsupported record flags")
        at, stored = loc * 16, stored * 16
        check(start <= at and 0 < stored <= MAX_MEMBER and at + stored <= size,
              "archive entry outside payload")
        check(0 < length <= MAX_MEMBER, "invalid expanded size")
        total += length
        check(total <= MAX_ARCHIVE, "archive output limit exceeded")
        entries.append((at, stored, length, struct.unpack_from("<I", table, name)[0]))
    cursor = start
    for at, stored, _, _ in sorted(entries):
        check(at >= cursor, "overlapping archive entries")
        cursor = at + stored
    return entries


def chunks(src, at, stored, length):
    src.seek(at)
    raw = ((length + 15) & ~15) == stored
    if raw:
        left = length
        while left:
            buf = src.read(min(left, 1 << 20))
            check(buf, "truncated file")
            left -= len(buf)
            yield buf
        check(not any(src.read(stored - length)), "unexpected file padding")
        return
    # Independent zlib streams, no more than 64 KiB of output per block.
    left, buf, count = length, b"", 0
    while left:
        count += 1
        check(count <= (length + 65535) // 65536, "too many compressed blocks")
        decoder = zlib.decompressobj()
        block_size = min(65536, left)
        made = 0
        while not decoder.eof:
            if not buf:
                buf = src.read(min(stored, 65536))
                check(buf, "truncated zlib block")
                stored -= len(buf)
            try:
                data = decoder.decompress(buf, block_size - made + 1)
            except zlib.error as exc:
                raise ValueError(f"invalid zlib data at offset {at}") from exc
            made += len(data)
            check(made <= block_size, "zlib output overrun")
            buf = decoder.unused_data if decoder.eof else decoder.unconsumed_tail
            if data:
                yield data
        check(made == block_size, "incomplete zlib block")
        left -= made
    check(stored + len(buf) < 16 and not any(buf + src.read(stored)), "trailing archive data")


def members(path, ordinary):
    try:
        size = path.stat().st_size
        check(path.is_file() and size <= MAX_ARCHIVE, "archive too large or not a file")
        with path.open("rb") as src:
            entries = directory(src, size)
            names = read_names(path, ordinary)
            check(len(names) == len(entries), "expected exactly one name per file")
            for at, stored, length, key in entries:
                name = names.pop(key, None)
                check(name, "missing or repeated name; check .rpf.names")
                yield name, length, chunks(src, at, stored, length)
    except (OSError, ValueError, zlib.error) as error:
        raise ValueError(f"{path}: {error}") from error
