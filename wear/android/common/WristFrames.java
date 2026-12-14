package com.strengthvela.testlink;

import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;

/** Shared by the two APKs. Length is a byte count, not the UTF-16 string length. */
public final class WristFrames {
    private WristFrames() {}
    static final int LIMIT = 4096;

    public static String read(DataInputStream input) throws IOException {
        int size = input.readUnsignedShort();
        if (size < 2 || size > LIMIT) throw new IOException("frame size");
        byte[] bytes = new byte[size];
        input.readFully(bytes);
        return new String(bytes, StandardCharsets.UTF_8);
    }

    public static void write(DataOutputStream output, String raw) throws IOException {
        byte[] bytes = raw.getBytes(StandardCharsets.UTF_8);
        if (bytes.length < 2 || bytes.length > LIMIT) throw new IOException("frame size");
        output.writeShort(bytes.length);
        output.write(bytes);
    }
}
