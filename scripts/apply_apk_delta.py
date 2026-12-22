"""Apply a LYD1 delta patch produced by scripts/apk_delta.py and verify exact SHA-256."""
import argparse
import hashlib
from pathlib import Path
import struct
import zlib

CHUNK = 131072


class _ZlibReader:
    def __init__(self, stream):
        self._stream = stream
        self._decomp = zlib.decompressobj()
        self._buf = bytearray()
        self._eof = False

    def read_exact(self, n):
        while len(self._buf) < n:
            if self._eof:
                raise ValueError("Truncated LYD1 patch stream")
            raw = self._stream.read(CHUNK)
            if not raw:
                self._buf.extend(self._decomp.flush())
                self._eof = True
                if len(self._buf) < n:
                    raise ValueError("Truncated LYD1 patch stream")
                break
            self._buf.extend(self._decomp.decompress(raw))
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def read_some(self, limit):
        while not self._buf:
            if self._eof:
                return b""
            raw = self._stream.read(CHUNK)
            if not raw:
                self._buf.extend(self._decomp.flush())
                self._eof = True
                break
            self._buf.extend(self._decomp.decompress(raw))
        if not self._buf:
            return b""
        n = min(limit, len(self._buf))
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def ensure_eof(self):
        if self._buf:
            raise ValueError("Unexpected trailing data in LYD1 stream")
        while not self._eof:
            raw = self._stream.read(CHUNK)
            if not raw:
                tail = self._decomp.flush()
                self._eof = True
                if tail:
                    raise ValueError("Unexpected trailing data after zlib flush")
                break
            extra = self._decomp.decompress(raw)
            if extra:
                raise ValueError("Unexpected trailing data in LYD1 stream")
        if not self._decomp.eof:
            raise ValueError("Incomplete zlib stream")


def sha256_bytes(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").digest()


def apply_delta(base, patch, output, expected_sha256=None, expected_size=None):
    if output.exists():
        raise FileExistsError(f"Output already exists: {output}")
    base_size = base.stat().st_size
    actual_base_sha = sha256_bytes(base)
    tmp = output.with_name(output.name + ".tmp")
    if tmp.exists():
        tmp.unlink()

    try:
        with base.open("rb") as src, patch.open("rb") as pf, tmp.open("wb") as out:
            reader = _ZlibReader(pf)
            header = reader.read_exact(76)
            if header[:4] != b"LYD1":
                raise ValueError("Invalid LYD1 magic")
            header_base_sha = header[4:36]
            header_target_sha = header[36:68]
            (target_size,) = struct.unpack(">Q", header[68:76])

            if actual_base_sha != header_base_sha:
                raise ValueError(
                    f"Base SHA-256 mismatch: expected {header_base_sha.hex()}, got {actual_base_sha.hex()}"
                )
            if expected_sha256 is not None and header_target_sha.hex() != expected_sha256.lower():
                raise ValueError(
                    f"Header target SHA-256 mismatch: expected {expected_sha256.lower()}, got {header_target_sha.hex()}"
                )
            if expected_size is not None and target_size != expected_size:
                raise ValueError(f"Header target size mismatch: expected {expected_size}, got {target_size}")

            hasher = hashlib.sha256()
            written = 0
            while written < target_size:
                (op,) = struct.unpack(">B", reader.read_exact(1))
                if op == 0:
                    (length,) = struct.unpack(">I", reader.read_exact(4))
                    if length <= 0 or written + length > target_size:
                        raise ValueError(f"Invalid literal length {length}")
                    rem = length
                    while rem > 0:
                        block = reader.read_some(min(rem, CHUNK))
                        if not block:
                            raise ValueError("Unexpected EOF in literal payload")
                        out.write(block)
                        hasher.update(block)
                        rem -= len(block)
                    written += length
                elif op == 1:
                    length, offset = struct.unpack(">IQ", reader.read_exact(12))
                    if length <= 0 or offset + length > base_size or written + length > target_size:
                        raise ValueError(f"Invalid copy range offset={offset} length={length}")
                    src.seek(offset)
                    rem = length
                    while rem > 0:
                        block = src.read(min(rem, CHUNK))
                        if not block:
                            raise ValueError("Unexpected EOF in base APK")
                        out.write(block)
                        hasher.update(block)
                        rem -= len(block)
                    written += length
                else:
                    raise ValueError(f"Unknown LYD1 opcode {op}")

            reader.ensure_eof()
            actual_target_sha = hasher.digest()
            if actual_target_sha != header_target_sha:
                raise ValueError(
                    f"Reconstructed SHA-256 mismatch: expected {header_target_sha.hex()}, got {actual_target_sha.hex()}"
                )
        tmp.replace(output)
        return target_size, header_target_sha.hex()
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("patch", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--expected-sha256", default=None)
    parser.add_argument("--expected-size", type=int, default=None)
    args = parser.parse_args()
    size, digest = apply_delta(
        args.base,
        args.patch,
        args.output,
        expected_sha256=args.expected_sha256,
        expected_size=args.expected_size,
    )
    print(f"Reconstructed {args.output.name}: {size} bytes sha256:{digest}")


if __name__ == "__main__":
    main()
