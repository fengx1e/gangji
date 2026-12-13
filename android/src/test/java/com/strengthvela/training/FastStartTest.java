package com.strengthvela.training;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.File;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public final class FastStartTest {
    @Rule public TemporaryFolder folder = new TemporaryFolder();

    private static int find(byte[] data, String type, int from) {
        byte[] name = type.getBytes(StandardCharsets.ISO_8859_1);
        outer:
        for (int i = Math.max(from, 4); i + 4 <= data.length; i++) {
            for (int j = 0; j < 4; j++) if (data[i + j] != name[j]) continue outer;
            return i - 4;
        }
        return -1;
    }

    /** Chunk offsets of every track (stco tables), in file order. */
    private static List<Long> chunks(byte[] data) {
        List<Long> out = new ArrayList<>();
        ByteBuffer buffer = ByteBuffer.wrap(data);
        for (int at = find(data, "stco", 0); at >= 0; at = find(data, "stco", at + 8)) {
            int count = buffer.getInt(at + 12);
            for (int i = 0; i < count; i++) out.add(buffer.getInt(at + 16 + i * 4) & 0xFFFFFFFFL);
        }
        return out;
    }

    @Test public void theIndexMovesFirstAndEveryChunkStillPointsAtItsData() throws Exception {
        File file = folder.newFile("clip.mp4");
        try (InputStream in = getClass().getResourceAsStream("/clip-moov-last.mp4")) {
            Files.write(file.toPath(), in.readAllBytes());
        }
        byte[] before = Files.readAllBytes(file.toPath());
        assertTrue(find(before, "moov", 0) > find(before, "mdat", 0));

        assertTrue(FastStart.apply(file));
        byte[] after = Files.readAllBytes(file.toPath());
        assertEquals(before.length, after.length);
        assertTrue(find(after, "moov", 0) < find(after, "mdat", 0));
        assertArrayEquals(Arrays.copyOf(before, 8), Arrays.copyOf(after, 8));

        List<Long> old = chunks(before), moved = chunks(after);
        assertEquals(old.size(), moved.size());
        assertTrue(old.size() >= 2);
        for (int i = 0; i < old.size(); i++) {
            int a = (int) (long) old.get(i), b = (int) (long) moved.get(i);
            assertArrayEquals("chunk " + i, Arrays.copyOfRange(before, a, a + 16), Arrays.copyOfRange(after, b, b + 16));
        }
        // Once done there is nothing to do.
        assertFalse(FastStart.apply(file));
    }

    @Test public void filesThatAreNotMp4AreLeftAlone() throws Exception {
        File file = folder.newFile("not.mp4");
        Files.write(file.toPath(), "GIF89a not a box tree".getBytes(StandardCharsets.US_ASCII));
        assertFalse(FastStart.apply(file));
        assertEquals("GIF89a not a box tree", new String(Files.readAllBytes(file.toPath()), StandardCharsets.US_ASCII));
    }
}
