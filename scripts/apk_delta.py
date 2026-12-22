"""Build a LYD1 patch from the final, signed Android APKs without re-encoding ZIP entries."""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import zipfile
import zlib


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").digest()


def payloads(path):
    with zipfile.ZipFile(path) as archive, path.open("rb") as f:
        for item in sorted(archive.infolist(), key=lambda i: i.header_offset):
            f.seek(item.header_offset + 26)
            name, extra = struct.unpack("<HH", f.read(4))
            yield item.filename, (f.tell() + name + extra, item.compress_size)


def build(base, target, dest):
    """Big endian, zlib stream. Copy only byte-identical ranges. Include the new signature verbatim."""
    old = dict(payloads(base))
    pos = 0
    compress = zlib.compressobj(9)
    with base.open("rb") as src, target.open("rb") as apk, dest.open("xb") as out:
        def put(data):
            out.write(compress.compress(data))

        def literal(start, end):
            if end <= start:
                return
            put(struct.pack(">BI", 0, end - start))
            apk.seek(start)
            while start < end:
                chunk = apk.read(min(end - start, 131072))
                if not chunk:
                    raise ValueError("Truncated APK")
                put(chunk)
                start += len(chunk)

        put(b"LYD1" + sha(base) + sha(target) + struct.pack(">Q", target.stat().st_size))
        for name, (offset, size) in payloads(target):
            if size < 128 or name not in old or size != old[name][1]:
                continue
            start = old[name][0]
            src.seek(start)
            apk.seek(offset)
            if any(src.read(n) != apk.read(n) for n in
                   (min(131072, size - at) for at in range(0, size, 131072))):
                continue
            literal(pos, offset)
            put(struct.pack(">BIQ", 1, size, start))
            pos = offset + size
        literal(pos, target.stat().st_size)
        out.write(compress.flush())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("bases", nargs="+", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"LaiYingDe-Android-\d+\.\d+\.\d+(?:-b\d+)?\.apk", args.target.name):
        parser.error("Use the signed release file name")
    args.out.mkdir(parents=True, exist_ok=True)
    for base in args.bases:
        name = args.target.stem + "-from-" + sha(base).hex() + ".lyd"
        dest = args.out / name
        build(base, args.target, dest)
        print(sha(dest).hex(), name, dest.stat().st_size)


if __name__ == "__main__":
    main()
