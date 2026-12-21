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
        assertTrue(CustomMedia.validKey("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d"));
        assertFalse(CustomMedia.validKey("ex_0025"));
        assertFalse(CustomMedia.validKey("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d/../x"));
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
        final java.util.List<Integer> edges = new java.util.ArrayList<>();

        @Override public void video(File input, File output, int edge, int bitRate) throws IOException {
            videos++;
            edges.add(edge);
            if (fail) throw new IOException("decoder missing");
            Files.write(output.toPath(), MP4);
        }

        @Override public boolean gif(File input, File output, int edge, int bitRate) throws IOException {
            gifs++;
            edges.add(edge);
            if (fail) throw new IOException("decoder missing");
            Files.write(output.toPath(), MP4);
            return true;
        }
    }

    @Test public void videosAndGifsAreConvertedToMp4() throws Exception {
        File dir = folder.newFolder("custom-media");
        FakeConverter converter = new FakeConverter();
        CustomMedia media = new CustomMedia(dir, converter);
        CustomMedia.Saved gif = media.save("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", () -> new ByteArrayInputStream(GIF));
        assertEquals(CustomMedia.Kind.MP4, gif.kind());
        assertNull(gif.unconverted());
        Thread.sleep(2);
        CustomMedia.Saved webm = media.save("lyd_c_99999999999999999999999999999999", () -> new ByteArrayInputStream(bytes("\u001a\u0045\u00df\u00a3", 64)));
        assertEquals(CustomMedia.Kind.MP4, webm.kind());
        // Each clip once at 720 for the detail view, then its 720 copy again at 360 for the lists.
        assertEquals(3, converter.videos);
        assertEquals(1, converter.gifs);
        assertEquals(java.util.List.of(720, 360, 720, 360), converter.edges);
        for (String name : dir.list()) assertTrue(name, name.matches("lyd_c_[0-9a-f]{32}-\\d{13}(-small)?\\.mp4"));
        JSONObject item = media.list().getJSONObject("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d");
        assertEquals("video", item.getString("type"));
        assertTrue(item.getString("small").startsWith(item.getString("file").replace(".mp4", "")));
    }

    @Test public void whatCannotBeConvertedIsKeptAsItCame() throws Exception {
        File dir = folder.newFolder("custom-media");
        FakeConverter converter = new FakeConverter();
        converter.fail = true;
        CustomMedia media = new CustomMedia(dir, converter);
        CustomMedia.Saved gif = media.save("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", () -> new ByteArrayInputStream(GIF));
        assertEquals(CustomMedia.Kind.GIF, gif.kind());
        assertEquals("decoder missing", gif.unconverted());
        CustomMedia.Saved mp4 = media.save("lyd_c_99999999999999999999999999999999", () -> new ByteArrayInputStream(MP4));
        assertEquals(CustomMedia.Kind.MP4, mp4.kind());
        // Nothing converted, so no list copy: lists show the poster.
        assertFalse(media.list().getJSONObject("lyd_c_99999999999999999999999999999999").has("small"));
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
        assertEquals(CustomMedia.Kind.GIF, media.save("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", () -> new ByteArrayInputStream(GIF)).kind());
        Thread.sleep(2);
        // A video replaces the GIF. The poster needs the Android media framework, so none is made here.
        assertEquals(CustomMedia.Kind.MP4, media.save("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", () -> new ByteArrayInputStream(MP4)).kind());
        media.save("lyd_c_99999999999999999999999999999999", () -> new ByteArrayInputStream(GIF));
        String[] files = dir.list();
        Arrays.sort(files);
        assertEquals(2, files.length);
        assertTrue(files[0].matches("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d-\\d{13}\\.mp4"));
        JSONObject list = media.list();
        assertEquals("video", list.getJSONObject("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d").getString("type"));
        assertEquals(files[0], list.getJSONObject("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d").getString("file"));
        assertEquals("image", list.getJSONObject("lyd_c_99999999999999999999999999999999").getString("type"));
        media.remove("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d");
        assertFalse(media.list().has("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d"));
        assertEquals(1, dir.list().length);
    }

    @Test public void unknownFormatsAndBadKeysAreRefusedWithoutLeftovers() throws Exception {
        File dir = folder.newFolder("custom-media");
        CustomMedia media = new CustomMedia(dir, new FakeConverter());
        assertThrows(IOException.class, () -> media.save("lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", () -> new ByteArrayInputStream(bytes("%PDF-1.7", 64))));
        assertThrows(IOException.class, () -> media.save("../evil", () -> new ByteArrayInputStream(GIF)));
        assertEquals(0, dir.list().length);
    }

    @Test public void clipsAreSquareAtTheirShortSideAtMostTheEdge() {
        assertEquals(720, VideoTranscoder.side(1920, 1080, 720));
        assertEquals(720, VideoTranscoder.side(1080, 1920, 720));
        assertEquals(360, VideoTranscoder.side(1080, 1920, 360));
        // Small GIFs are not blown up.
        assertEquals(240, VideoTranscoder.side(320, 240, 720));
        assertEquals(16, VideoTranscoder.side(3, 3, 720));
    }

    @Test public void framesAreTurnedClockwiseAsTheVideoAsks() {
        // Corners: bottom-left, bottom-right, top-left, top-right. Turning 90° clockwise puts the picture's
        // bottom-right corner at the bottom-left of the output.
        assertArrayEquals(new float[]{0, 0, 1, 0, 0, 1, 1, 1}, VideoTranscoder.squareCorners(0, 10, 10, false), 0);
        assertArrayEquals(new float[]{1, 0, 1, 1, 0, 0, 0, 1}, VideoTranscoder.squareCorners(90, 10, 10, false), 0);
        assertArrayEquals(new float[]{1, 1, 0, 1, 1, 0, 0, 0}, VideoTranscoder.squareCorners(180, 10, 10, false), 0);
        assertArrayEquals(new float[]{0, 1, 0, 0, 1, 1, 1, 0}, VideoTranscoder.squareCorners(-90, 10, 10, false), 0);
    }

    @Test public void theCentreSquareIsCutAfterTurning() {
        // Landscape: the middle 1080 of 1920 columns.
        assertArrayEquals(new float[]{0.21875f, 0, 0.78125f, 0, 0.21875f, 1, 0.78125f, 1},
                VideoTranscoder.squareCorners(0, 1920, 1080, false), 1e-6f);
        // A phone held upright: stored 1920×1080 turned 90°, shown 1080×1920, the middle rows of the picture.
        assertArrayEquals(new float[]{0.78125f, 0, 0.78125f, 1, 0.21875f, 0, 0.21875f, 1},
                VideoTranscoder.squareCorners(90, 1080, 1920, false), 1e-6f);
        // Bitmaps run top row first: the bottom-left corner samples the last row.
        assertArrayEquals(new float[]{0.125f, 1, 0.875f, 1, 0.125f, 0, 0.875f, 0},
                VideoTranscoder.squareCorners(0, 400, 300, true), 1e-6f);
    }

    @Test public void framesAreThinnedToThirtyASecond() {
        assertTrue(VideoTranscoder.keepFrame(0, -1));
        assertFalse(VideoTranscoder.keepFrame(16_667, 0));
        assertTrue(VideoTranscoder.keepFrame(33_333, 0));
        assertTrue(VideoTranscoder.keepFrame(33_000, 0));
    }
}
