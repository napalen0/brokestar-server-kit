"""Merge compatible PSIN vehiclecontent.zmt files at publish time.

Keep the first file's block identities, unrelated arrays and schema. Only
extend existing vehicle groups; reject ambiguous definitions atomically.
"""
import struct

ROOT, GROUPS, FILES, TEXT, MODELS = 0x3021e8c0, 0xbd74776b, 0x44, 0x10, 0x4a
PAD = 0xaaaaaaaaaaaaaaaa
LIMIT = 8 << 20
MAX_ROWS = 65536


def require(test, reason):
    if not test:
        raise ValueError(f"vehiclecontent.zmt: {reason}")


def checksum(data):
    h = 0x3fac7125
    for byte in memoryview(data).cast('b'):
        h = ((h + byte) * 1025) & 0xffffffff
        h ^= h >> 6
    h = (h * 9) & 0xffffffff
    return ((h ^ (h >> 11)) * 32769) & 0xffffffff


def align(n):
    return (n + 15) & ~15


class VehicleList:
    def __init__(self, data):
        require(48 <= len(data) <= LIMIT and data.startswith(b"PSIN"), "invalid PSIN")
        tag, size, total, check, self.platform = struct.unpack_from(">4sIII4s", data, len(data)-20)
        require((tag, size, total) == (b"CHKS", 20, len(data)), "invalid trailer")
        require(checksum(data[:-12] + bytes(8) + data[-4:]) == check, "invalid checksum")
        end = struct.unpack_from(">I", data, 4)[0]
        require(32 <= end <= len(data)-20, "invalid section size")
        self.schema = data[end:-20]
        self.blocks = []
        self.types = []
        lengths = []
        pos = 8
        while pos + 16 <= end:
            kind, length, marker = struct.unpack_from("<IIQ", data, pos)
            if marker != PAD:
                break
            require(len(lengths) < 4096, "excessive block count")
            self.types.append(kind)
            lengths.append(length)
            pos += 16
        pos = align(pos)
        for size in lengths:
            require(pos + size <= end, "truncated block")
            self.blocks.append(bytearray(data[pos:pos+size]))
            pos = align(pos + size)
        require(pos == end and self.types.count(ROOT) == 1, "invalid directory")
        self.root = self.blocks[self.types.index(ROOT)]
        require(len(self.root) == 144, "unrecognized root")
        self.names = []
        self.groups = {}
        self.locations = {}
        self.cost = 0
        for item in self.array(self.root, 128, FILES, 16):
            if item[15] & 128:
                n = item[15] & 127
                require(n < 16, "invalid inline name")
                name = item[:n]
            else:
                ref, n = struct.unpack_from("<QH", item)
                require(n <= 1024, "name too long")
                name = self.slice(ref, TEXT, n)
            require(name and b"\0" not in name, "bad file name")
            self.names.append(bytes(name))
        group_items = self.array(self.root, 96, GROUPS, 24)
        for item in group_items:
            key = struct.unpack_from("<I", item)[0]
            require(key not in self.groups, "duplicate group")
            self.groups[key] = [bytes(v) for v in self.array(item, 8, MODELS, 4)]
            self.locations[key] = item

    def slice(self, ref, kind, size):
        index, at = (ref & 0xfffff) - 1, ref >> 20
        require(0 <= index < len(self.blocks) and self.types[index] == kind
                and at + size <= len(self.blocks[index]), "invalid reference")
        return memoryview(self.blocks[index])[at:at+size]

    def array(self, holder, at, kind, stride):
        capacity, count, ref = struct.unpack_from("<IIQ", holder, at)
        self.cost += count
        require(0 < count <= capacity and self.cost <= MAX_ROWS, "invalid array size")
        b = self.slice(ref, kind, count*stride)
        return [b[i:i+stride] for i in range(0, len(b), stride)]

    def append(self, kind, data):
        require(len(self.blocks) < 4096, "too many blocks")
        self.types.append(kind)
        self.blocks.append(bytearray(data))
        return len(self.blocks)

    def combine(self, others):
        seen = {n.lower() for n in self.names}
        known = {k:set(v) for k,v in self.groups.items()}
        changed = set()
        extras = []
        for other in others:
            require(self.platform == other.platform and self.schema == other.schema, "incompatible schemas")
            for name in other.names:
                if name.lower() not in seen:
                    seen.add(name.lower())
                    extras.append(name)
            for key, values in other.groups.items():
                require(key in self.groups, "incompatible vehicle groups")
                for value in values:
                    if value not in known[key]:
                        known[key].add(value)
                        self.groups[key].append(value)
                        changed.add(key)
            require(len(seen)+sum(map(len, self.groups.values()))+len(self.groups) <= MAX_ROWS,
                    "merged list too large")
        for key in sorted(changed):
            values = self.groups[key]
            index = self.append(MODELS, b"".join(values))
            struct.pack_into("<IIQ", self.locations[key], 8, len(values), len(values), index)
        if extras:
            strings = bytearray()
            rows = bytearray().join(self.array(self.root, 128, FILES, 16))
            pool = len(self.blocks)+1
            for name in extras:
                n = len(name)
                rows.extend(struct.pack("<QHHI", len(strings)<<20 | pool, n, n+1, 1))
                strings.extend(name + b"\0")
            self.append(TEXT, strings)
            index = self.append(FILES, rows)
            struct.pack_into("<IIQ", self.root, 128, len(rows)//16, len(rows)//16, index)
        return self.encode()

    def encode(self):
        body = bytearray(b"PSIN\0\0\0\0")
        for kind, block in zip(self.types, self.blocks):
            body.extend(struct.pack("<IIQ", kind, len(block), PAD))
        body.extend(b"p" * (-len(body) % 16))
        for block in self.blocks:
            body.extend(block)
            body.extend(bytes(-len(body) % 16))
        struct.pack_into(">I", body, 4, len(body))
        body.extend(self.schema)
        body.extend(struct.pack(">4sIII4s", b"CHKS", 20, 0, 0, self.platform))
        require(len(body) <= LIMIT, "output too large")
        struct.pack_into(">II", body, len(body)-12, len(body), checksum(body))
        return bytes(body)
