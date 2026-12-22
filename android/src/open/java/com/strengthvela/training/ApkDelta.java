package com.strengthvela.training;

import java.io.BufferedInputStream;
import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.RandomAccessFile;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.zip.InflaterInputStream;

/** LYD1 patches are data only. A single bounded pass produces the exact signed target. */
final class ApkDelta {
    private static final int BLOCK = 131072;
    private ApkDelta() {}

    private static MessageDigest digest() {
        try { return MessageDigest.getInstance("SHA-256"); }
        catch (NoSuchAlgorithmException impossible) { throw new AssertionError(impossible); }
    }

    private static String hex(byte[] bytes) {
        StringBuilder value = new StringBuilder(64);
        for (byte b : bytes) value.append(Integer.toHexString(256 | (b & 255)).substring(1));
        return value.toString();
    }

    static String sha(File file) throws IOException {
        MessageDigest hash = digest();
        try (FileInputStream in = new FileInputStream(file)) {
            byte[] buf = new byte[BLOCK];
            for (int n; (n = in.read(buf)) >= 0;) hash.update(buf, 0, n);
        }
        return hex(hash.digest());
    }

    static void apply(File base, File patch, File output, String from, String to, long size) throws IOException {
        if (!sha(base).equals(from) || size <= 0 || size > (2L << 30))
            throw new IOException("Wrong base or length");
        File part = new File(output.getParentFile(), output.getName() + ".part");
        try {
            write(base,patch,part,from,to,size);
            if (!part.renameTo(output)) throw new IOException("Cannot finalize APK");
        } finally {
            if (part.exists()) part.delete();
        }
    }

    private static void write(File base, File patch, File part, String from, String to, long size) throws IOException {
        try (RandomAccessFile apk = new RandomAccessFile(base,"r");
             DataInputStream in = new DataInputStream(new BufferedInputStream(new InflaterInputStream(
                     new BufferedInputStream(new FileInputStream(patch), BLOCK)), BLOCK));
             BufferedOutputStream out = new BufferedOutputStream(new FileOutputStream(part), BLOCK)) {
            if (in.readInt() != 0x4c594431) throw new IOException("Unsupported delta");
            byte[] source = new byte[32], target = new byte[32];
            in.readFully(source);
            in.readFully(target);
            if (!from.equals(hex(source)) || !to.equals(hex(target)) || in.readLong() != size)
                throw new IOException("Delta for another release");
            long left = size;
            byte[] block = new byte[BLOCK];
            MessageDigest hash = digest();
            int ops = 0;
            while (left > 0) {
                int op = in.readUnsignedByte();
                long count = Integer.toUnsignedLong(in.readInt());
                if (++ops > 100000 || op > 1 || count == 0 || count > left)
                    throw new IOException("Invalid delta operation");
                if (op == 1) {
                    long start = in.readLong();
                    if (start < 0 || start > apk.length() - count) throw new IOException("Invalid range");
                    apk.seek(start);
                }
                left -= count;
                while (count > 0) {
                    int n = (int) Math.min(count, BLOCK);
                    if (op == 1) apk.readFully(block,0,n);
                    else in.readFully(block,0,n);
                    out.write(block,0,n);
                    hash.update(block,0,n);
                    count -= n;
                }
            }
            if (in.read() != -1 || !to.equals(hex(hash.digest()))) throw new IOException("Bad output");
        }
    }
}
