package com.strengthvela.training;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertThrows;
import static org.junit.Assert.assertTrue;

import org.json.JSONObject;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

public final class CustomMediaTest {
    @Rule public TemporaryFolder folder = new TemporaryFolder();

    private static byte[] bytes(String head, int size) {
        byte[] out = new byte[size];
        byte[] h = head.getBytes(StandardCharsets.ISO_8859_1);
        System.arraycopy(h, 0, out, 0, h.length);
        return out;
    }

    private static final byte[] GIF = bytes("GIF89a", 64);
    private static final byte[] MP4 = bytes("\0\0\0\u0018ftypisom", 128);

    @Test public void sniffsTheKindsWeKeep() {
        assertEquals(CustomMedia.Kind.GIF, CustomMedia.sniff(GIF));
        assertEquals(CustomMedia.Kind.MP4, CustomMedia.sniff(MP4));
        assertEquals(CustomMedia.Kind.PICTURE, CustomMedia.sniff(bytes("\0\0\0\u0018ftypheic", 32)));
        assertEquals(CustomMedia.Kind.PICTURE, CustomMedia.sniff(bytes("ÿØÿà", 32)));
        assertEquals(CustomMedia.Kind.PICTURE, CustomMedia.sniff(bytes("\u0089PNG\r\n", 32)));
        assertEquals(CustomMedia.Kind.PICTURE, CustomMedia.sniff(bytes("RIFF\0\0\0\0WEBP", 32)));
        assertEquals(CustomMedia.Kind.WEBM, CustomMedia.sniff(bytes("\u001aEß£", 32)));
        assertNull(CustomMedia.sniff(bytes("%PDF-1.7", 32)));
        assertNull(CustomMedia.sniff(new byte[4]));
    }

    @Test public void onlyCustomExerciseKeysAreAccepted() {
        assertTrue(CustomMedia.validKey("cx_1a2b3c4d"));
        assertFalse(CustomMedia.validKey("ex_0025"));
        assertFalse(CustomMedia.validKey("cx_1a2b3c4d/../x"));
        assertFalse(CustomMedia.validKey(null));
    }

    @Test public void rangesAreClippedToTheFile() {
        assertArrayEquals(new long[]{0, 99}, CustomMedia.range("bytes=0-", 100));
        assertArrayEquals(new long[]{10, 19}, CustomMedia.range("bytes=10-19", 100));
        assertArrayEquals(new long[]{90, 99}, CustomMedia.range("bytes=90-500", 100));
        assertArrayEquals(new long[]{80, 99}, CustomMedia.range("bytes=-20", 100));
        assertNull(CustomMedia.range("bytes=100-", 100));
        assertNull(CustomMedia.range("bytes=20-10", 100));
        assertNull(CustomMedia.range("items=0-1", 100));
        assertNull(CustomMedia.range(null, 100));
    }

    @Test public void savingReplacesTheEarlierFileAndListsTheNewest() throws Exception {
        File dir = folder.newFolder("custom-media");
        CustomMedia media = new CustomMedia(dir);
        assertEquals(CustomMedia.Kind.GIF, media.save("cx_1a2b3c4d", () -> new ByteArrayInputStream(GIF)));
        Thread.sleep(2);
        // A video replaces the GIF. The poster needs the Android media framework, so none is made here.
        assertEquals(CustomMedia.Kind.MP4, media.save("cx_1a2b3c4d", () -> new ByteArrayInputStream(MP4)));
        media.save("cx_99999999", () -> new ByteArrayInputStream(GIF));
        String[] files = dir.list();
        Arrays.sort(files);
        assertEquals(2, files.length);
        assertTrue(files[0].matches("cx_1a2b3c4d-\\d{13}\\.mp4"));
        JSONObject list = media.list();
        assertEquals("video", list.getJSONObject("cx_1a2b3c4d").getString("type"));
        assertEquals(files[0], list.getJSONObject("cx_1a2b3c4d").getString("file"));
        assertEquals("image", list.getJSONObject("cx_99999999").getString("type"));
        media.remove("cx_1a2b3c4d");
        assertFalse(media.list().has("cx_1a2b3c4d"));
        assertEquals(1, dir.list().length);
    }

    @Test public void unknownFormatsAndBadKeysAreRefusedWithoutLeftovers() throws Exception {
        File dir = folder.newFolder("custom-media");
        CustomMedia media = new CustomMedia(dir);
        assertThrows(IOException.class, () -> media.save("cx_1a2b3c4d", () -> new ByteArrayInputStream(bytes("%PDF-1.7", 64))));
        assertThrows(IOException.class, () -> media.save("../evil", () -> new ByteArrayInputStream(GIF)));
        assertEquals(0, dir.list().length);
    }
}
