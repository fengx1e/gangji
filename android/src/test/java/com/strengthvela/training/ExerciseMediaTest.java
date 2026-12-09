package com.strengthvela.training;

import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.zip.ZipEntry;
import java.util.zip.ZipInputStream;
import java.util.zip.ZipOutputStream;

import static org.junit.Assert.assertArrayEquals;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertThrows;

public class ExerciseMediaTest {
    @Test public void acceptsOnlyNumberedGifsAtKnownArchivePaths() {
        assertEquals("0025.gif", ExerciseMedia.archiveGifName("media/0025.gif"));
        assertEquals("0025.gif", ExerciseMedia.archiveGifName("0025.gif"));
        assertNull(ExerciseMedia.archiveGifName("media/../0025.gif"));
        assertNull(ExerciseMedia.archiveGifName("media/other/0025.gif"));
        assertNull(ExerciseMedia.archiveGifName("media/0025.html"));
    }

    @Rule public TemporaryFolder folder = new TemporaryFolder();

    private static byte[] gif(int marker) {
        byte[] bytes = "GIF89a....".getBytes(StandardCharsets.US_ASCII);
        bytes[6] = (byte) marker;
        return bytes;
    }

    private static ZipInputStream zip(Object... entries) throws Exception {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (ZipOutputStream out = new ZipOutputStream(bytes)) {
            for (int i = 0; i < entries.length; i += 2) {
                out.putNextEntry(new ZipEntry((String) entries[i]));
                out.write((byte[]) entries[i + 1]);
                out.closeEntry();
            }
        }
        return new ZipInputStream(new ByteArrayInputStream(bytes.toByteArray()));
    }

    /** The pack inside the APK with animations is read as a stream; GIFs already on the phone stay as they are. */
    @Test public void bundledPackAddsMissingGifsOnly() throws Exception {
        File dir = folder.newFolder("exercise-media");
        Files.write(new File(dir, "0025.gif").toPath(), gif(1));
        int added = ExerciseMedia.readStream(zip("README.txt", new byte[] {1}, "media/0025.gif", gif(2),
                "media/0043.gif", gif(3), "media/notes.txt", new byte[] {4}), dir);
        assertEquals(1, added);
        assertArrayEquals(gif(1), Files.readAllBytes(new File(dir, "0025.gif").toPath()));
        assertArrayEquals(gif(3), Files.readAllBytes(new File(dir, "0043.gif").toPath()));
        String[] names = dir.list();
        Arrays.sort(names);
        assertArrayEquals(new String[] {"0025.gif", "0043.gif"}, names);
    }

    @Test public void bundledPackRejectsFilesThatAreNotGifs() throws Exception {
        File dir = folder.newFolder("exercise-media");
        assertThrows(java.io.IOException.class, () -> ExerciseMedia.readStream(zip("media/0001.gif", "<html>".getBytes(StandardCharsets.US_ASCII)), dir));
        assertFalse(new File(dir, "0001.gif").exists());
        assertEquals(0, dir.list().length);
    }
}
