package com.strengthvela.training;

import java.io.File;
import java.nio.file.Files;
import org.junit.Rule;
import org.junit.Test;
import org.junit.rules.TemporaryFolder;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public class LegacyExerciseCleanupTest {
    @Rule public TemporaryFolder root = new TemporaryFolder();

    @Test public void upgradeRemovesOnlyLegacyImportsAndInterruptedCopies() throws Exception {
        File files = root.newFolder("files"), cache = root.newFolder("cache");
        File gallery = root.newFolder("files", "exercise-media");
        File custom = root.newFolder("files", "custom-media");
        File photos = root.newFolder("files", "photos");
        for (String name : new String[]{"0025.gif","10022.gif","123456.gif","gif-10033.partial"}) {
            Files.createFile(gallery.toPath().resolve(name));
        }
        File archive = Files.createFile(cache.toPath().resolve("exercise-import-9423444.zip")).toFile();
        File other = Files.createFile(cache.toPath().resolve("backup.zip")).toFile();
        File own = Files.createFile(custom.toPath().resolve("0025.gif")).toFile();
        File photo = Files.createFile(photos.toPath().resolve("1222.gif")).toFile();
        LegacyExerciseCleanup.clean(files, cache);
        LegacyExerciseCleanup.clean(files, cache);
        assertFalse(gallery.exists());
        assertFalse(archive.exists());
        assertTrue(other.isFile());
        assertTrue(own.isFile());
        assertTrue(photo.isFile());
    }

    @Test public void noRecursiveRemovalOrUnknownFiles() throws Exception {
        File files = root.newFolder("files"), cache = root.newFolder("cache");
        File gallery = root.newFolder("files", "exercise-media");
        File other = Files.createFile(gallery.toPath().resolve("personal.gif")).toFile();
        File nested = root.newFolder("files", "exercise-media", "0025.gif");
        File legacy = Files.createFile(gallery.toPath().resolve("1111.gif")).toFile();
        LegacyExerciseCleanup.clean(files, cache);
        assertTrue(other.isFile());
        assertTrue(nested.isDirectory());
        assertFalse(legacy.exists());
    }
}
