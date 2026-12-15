package com.strengthvela.training;

import android.content.Context;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.util.regex.Pattern;

/** Remove only the files created by the former numeric GIF importer. Never follow links. */
final class LegacyExerciseCleanup {
    private static final Pattern IMPORTED = Pattern.compile("[0-9]{4,6}\\.gif|gif--?[0-9]+\\.partial");
    private static final Pattern TEMP_ARCHIVE = Pattern.compile("exercise-import--?[0-9]+\\.zip");

    static void start(Context app) {
        new Thread(() -> {
            try {
                clean(app.getFilesDir(), app.getCacheDir());
                app.deleteSharedPreferences("exercise-media");
            } catch (IOException | SecurityException ignored) {
                // Retry on the next launch. Nothing displays these files anymore.
            }
        }, "remove-old-exercise-gifs").start();
    }

    static void clean(File files, File cache) throws IOException {
        File gallery = new File(files, "exercise-media");
        removeMatching(gallery, IMPORTED);
        if (Files.isDirectory(gallery.toPath(), LinkOption.NOFOLLOW_LINKS)) {
            String[] remaining = gallery.list();
            if (remaining != null && remaining.length == 0) Files.deleteIfExists(gallery.toPath());
        }
        removeMatching(cache, TEMP_ARCHIVE);
    }

    private static void removeMatching(File dir, Pattern allowed) throws IOException {
        if (!Files.isDirectory(dir.toPath(), LinkOption.NOFOLLOW_LINKS)) return;
        File[] files = dir.listFiles();
        if (files == null) return;
        for (File file : files) {
            if (allowed.matcher(file.getName()).matches() &&
                    Files.isRegularFile(file.toPath(), LinkOption.NOFOLLOW_LINKS)) {
                Files.deleteIfExists(file.toPath());
            }
        }
    }
}
