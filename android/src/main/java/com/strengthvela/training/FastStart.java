package com.strengthvela.training;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

/**
 * Moves an MP4's index (the moov box) in front of the media data, as qt-faststart does. MediaMuxer writes the index
 * last, so a player has to read the end of the file before the first frame; with the index first it starts at once.
 * Chunk offsets (stco/co64) inside the index are moved by the same amount as the data they point at.
 */
final class FastStart {
    private FastStart() {}

    private record Box(String type, long offset, long size) {
        long end() { return offset + size; }
    }

    private static final Set<String> CONTAINERS = Set.of("moov", "trak", "mdia", "minf", "stbl", "edts", "udta", "mvex");

    /** Rewrites `file` with the index first. Returns false (and leaves it alone) when it already is, or is no MP4. */
    static boolean apply(File file) throws IOException {
        // Keep the original intact on failure. Windows also requires closing the input before replacement.
        File temp = File.createTempFile("laiyingde-", ".faststart", file.getAbsoluteFile().getParentFile());
        try {
            if (!writeIndexed(file, temp)) return false;
            Files.move(temp.toPath(), file.toPath(), StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING);
            return true;
        } finally {
            Files.deleteIfExists(temp.toPath());
        }
    }

    private static boolean writeIndexed(File file, File temp) throws IOException {
        List<Box> boxes = new ArrayList<>();
        try (RandomAccessFile in = new RandomAccessFile(file, "r")) {
            long length = in.length(), at = 0;
            while (at + 8 <= length) {
                in.seek(at);
                long size = in.readInt() & 0xFFFFFFFFL;
                byte[] name = new byte[4];
                in.readFully(name);
                if (size == 1) size = in.readLong();
                else if (size == 0) size = length - at;
                if (size < 8 || at + size > length) return false;
                boxes.add(new Box(new String(name, StandardCharsets.ISO_8859_1), at, size));
                at += size;
            }
            if (at != length) return false;
            int moovIndex = -1, mdatIndex = -1;
            for (int i = 0; i < boxes.size(); i++) {
                if (moovIndex < 0 && boxes.get(i).type().equals("moov")) moovIndex = i;
                if (mdatIndex < 0 && boxes.get(i).type().equals("mdat")) mdatIndex = i;
            }
            if (moovIndex < 0 || mdatIndex < 0 || moovIndex < mdatIndex) return false;
            Box moov = boxes.get(moovIndex), firstData = boxes.get(mdatIndex);
            if (moov.size() > 64L << 20) return false;
            byte[] index = new byte[(int) moov.size()];
            in.seek(moov.offset());
            in.readFully(index);
            // Everything from the first mdat up to the moov slides back by the index's size; what follows it stays.
            if (!shiftOffsets(ByteBuffer.wrap(index), 0, index.length, firstData.offset(), moov.offset(), moov.size())) return false;

            try (FileOutputStream out = new FileOutputStream(temp)) {
                byte[] buffer = new byte[256 << 10];
                for (int i = 0; i < boxes.size(); i++) {
                    if (i == mdatIndex) out.write(index);
                    if (i == moovIndex) continue;
                    Box box = boxes.get(i);
                    in.seek(box.offset());
                    for (long left = box.size(); left > 0; ) {
                        int count = (int) Math.min(buffer.length, left);
                        in.readFully(buffer, 0, count);
                        out.write(buffer, 0, count);
                        left -= count;
                    }
                }
                out.getFD().sync();
            }
            if (temp.length() != length) throw new IOException("faststart not saved");
            return true;
        }
    }

    /** Adds `shift` to every chunk offset in [from, to) within the boxes of `data` between start and end. */
    private static boolean shiftOffsets(ByteBuffer data, int start, int end, long from, long to, long shift) {
        int at = start;
        while (at + 8 <= end) {
            long size = data.getInt(at) & 0xFFFFFFFFL;
            String type = new String(new byte[]{data.get(at + 4), data.get(at + 5), data.get(at + 6), data.get(at + 7)},
                    StandardCharsets.ISO_8859_1);
            int header = 8;
            if (size == 1) { size = data.getLong(at + 8); header = 16; }
            else if (size == 0) size = end - at;
            if (size < header || at + size > end) return false;
            int body = at + header, stop = (int) (at + size);
            if (at == start && type.equals("moov") || CONTAINERS.contains(type)) {
                if (!shiftOffsets(data, body, stop, from, to, shift)) return false;
            } else if (type.equals("stco") || type.equals("co64")) {
                boolean wide = type.equals("co64");
                long count = data.getInt(body + 4) & 0xFFFFFFFFL;
                if (body + 8 + count * (wide ? 8 : 4) > stop) return false;
                for (int i = 0; i < count; i++) {
                    int entry = body + 8 + i * (wide ? 8 : 4);
                    long offset = wide ? data.getLong(entry) : data.getInt(entry) & 0xFFFFFFFFL;
                    if (offset < from || offset >= to) continue;
                    long moved = offset + shift;
                    if (wide) data.putLong(entry, moved);
                    else if (moved > 0xFFFFFFFFL) return false;
                    else data.putInt(entry, (int) moved);
                }
            }
            at = stop;
        }
        return at == end;
    }
}
