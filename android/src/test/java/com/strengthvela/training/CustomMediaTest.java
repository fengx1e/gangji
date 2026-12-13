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
import java.nio.file.Files;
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

    /** Stands in for the codecs: writes a marker MP4, or fails like a phone that cannot decode the input. */
    private static final class FakeConverter implements CustomMedia.Converter {
        boolean fail;
        int videos, gifs;

        @Override public void video(File input, File output) throws IOException {
            videos++;
            if (fail) throw new IOException("decoder missing");
            Files.write(output.toPath(), MP4);
        }

        @Override public boolean gif(File input, File output) throws IOException {
            gifs++;
            if (fail) throw new IOException("decoder missing");
            Files.write(output.toPath(), MP4);
            return true;
        }
    }

    @Test public void videosAndGifsAreConvertedToMp4() throws Exception {
        File dir = folder.newFolder("custom-media");
        FakeConverter converter = new FakeConverter();
        CustomMedia media = new CustomMedia(dir, converter);
        CustomMedia.Saved gif = media.save("cx_1a2b3c4d", () -> new ByteArrayInputStream(GIF));
        assertEquals(CustomMedia.Kind.MP4, gif.kind());
        assertNull(gif.unconverted());
        Thread.sleep(2);
        CustomMedia.Saved webm = media.save("cx_99999999", () -> new ByteArrayInputStream(bytes("\u001a\u0045\u00df\u00a3", 64)));
        assertEquals(CustomMedia.Kind.MP4, webm.kind());
        assertEquals(1, converter.videos);
        assertEquals(1, converter.gifs);
        for (String name : dir.list()) assertTrue(name, name.matches("cx_[0-9a-f]{8}-\\d{13}\\.mp4"));
    }

    @Test public void whatCannotBeConvertedIsKeptAsItCame() throws Exception {
        File dir = folder.newFolder("custom-media");
        FakeConverter converter = new FakeConverter();
        converter.fail = true;
        CustomMedia media = new CustomMedia(dir, converter);
        CustomMedia.Saved gif = media.save("cx_1a2b3c4d", () -> new ByteArrayInputStream(GIF));
        assertEquals(CustomMedia.Kind.GIF, gif.kind());
        assertEquals("decoder missing", gif.unconverted());
        CustomMedia.Saved mp4 = media.save("cx_99999999", () -> new ByteArrayInputStream(MP4));
        assertEquals(CustomMedia.Kind.MP4, mp4.kind());
        String[] files = dir.list();
        Arrays.sort(files);
        assertEquals(2, files.length);
        assertTrue(files[0].endsWith(".gif"));
        assertTrue(files[1].endsWith(".mp4"));
    }

    @Test public void savingReplacesTheEarlierFileAndListsTheNewest() throws Exception {
        File dir = folder.newFolder("custom-media");
        FakeConverter converter = new FakeConverter();
        converter.fail = true;
        CustomMedia media = new CustomMedia(dir, converter);
        assertEquals(CustomMedia.Kind.GIF, media.save("cx_1a2b3c4d", () -> new ByteArrayInputStream(GIF)).kind());
        Thread.sleep(2);
        // A video replaces the GIF. The poster needs the Android media framework, so none is made here.
        assertEquals(CustomMedia.Kind.MP4, media.save("cx_1a2b3c4d", () -> new ByteArrayInputStream(MP4)).kind());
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
        CustomMedia media = new CustomMedia(dir, new FakeConverter());
        assertThrows(IOException.class, () -> media.save("cx_1a2b3c4d", () -> new ByteArrayInputStream(bytes("%PDF-1.7", 64))));
        assertThrows(IOException.class, () -> media.save("../evil", () -> new ByteArrayInputStream(GIF)));
        assertEquals(0, dir.list().length);
    }

    @Test public void clipsAreScaledToTheCatalogSizeInStepsOf16() {
        assertArrayEquals(new int[]{720, 400}, VideoTranscoder.outputSize(1920, 1080));
        assertArrayEquals(new int[]{400, 720}, VideoTranscoder.outputSize(1080, 1920));
        assertArrayEquals(new int[]{720, 720}, VideoTranscoder.outputSize(1000, 1000));
        // Small GIFs are not blown up.
        assertArrayEquals(new int[]{320, 240}, VideoTranscoder.outputSize(320, 240));
        assertArrayEquals(new int[]{16, 16}, VideoTranscoder.outputSize(3, 3));
    }

    @Test public void framesAreTurnedClockwiseAsTheVideoAsks() {
        // Corners: bottom-left, bottom-right, top-left, top-right. Turning 90° clockwise puts the picture's
        // bottom-right corner at the bottom-left of the output.
        assertArrayEquals(new float[]{0, 0, 1, 0, 0, 1, 1, 1}, VideoTranscoder.rotatedCorners(0), 0);
        assertArrayEquals(new float[]{1, 0, 1, 1, 0, 0, 0, 1}, VideoTranscoder.rotatedCorners(90), 0);
        assertArrayEquals(new float[]{1, 1, 0, 1, 1, 0, 0, 0}, VideoTranscoder.rotatedCorners(180), 0);
        assertArrayEquals(new float[]{0, 1, 0, 0, 1, 1, 1, 0}, VideoTranscoder.rotatedCorners(-90), 0);
    }

    @Test public void framesAreThinnedToThirtyASecond() {
        assertTrue(VideoTranscoder.keepFrame(0, -1));
        assertFalse(VideoTranscoder.keepFrame(16_667, 0));
        assertTrue(VideoTranscoder.keepFrame(33_333, 0));
        assertTrue(VideoTranscoder.keepFrame(33_000, 0));
    }
}
