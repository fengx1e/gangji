package com.strengthvela.training;

import android.content.Context;
import android.net.Uri;
import android.webkit.WebResourceResponse;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.Arrays;
import java.util.Collections;
import java.util.Enumeration;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.regex.Pattern;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import java.util.zip.ZipInputStream;

final class ExerciseMedia {
    private static final String HOST = "appassets.androidplatform.net";
    private static final String PATH = "/exercise-media/";
    private static final Pattern FILE_NAME = Pattern.compile("[0-9]{4,6}\\.gif");
    private static final int MAX_GIF = 2 * 1024 * 1024;
    private static final int MAX_ARCHIVE = 256 * 1024 * 1024;
    private static final int MAX_GIFS = 2000;
    private static final ExecutorService IO = Executors.newSingleThreadExecutor();
    /** Present only in the APK built with the media pack (see android/build.gradle). */
    static final String BUNDLED = "exercise-media.zip";

    private final Context app;
    private final File directory;

    ExerciseMedia(Context context) {
        app = context.getApplicationContext();
        directory = new File(app.getFilesDir(), "exercise-media");
    }

    void importZip(Uri uri, java.util.function.Consumer<Exception> finished) {
        IO.execute(() -> {
            Exception error = null;
            try { importArchive(uri); }
            catch (IOException | RuntimeException failure) { error = failure; }
            finished.accept(error);
        });
    }

    /**
     * Copies the GIFs of an APK that carries the media pack into the app's own folder, so they stay after the
     * APK without the pack is installed over it. Runs once per install; files already saved are skipped.
     * Reports how many GIFs were added.
     */
    void installBundled(java.util.function.IntConsumer finished) {
        IO.execute(() -> {
            int added = 0;
            try {
                String[] assets = app.getAssets().list("");
                if (assets == null || !Arrays.asList(assets).contains(BUNDLED)) return;
                long installed = app.getPackageManager().getPackageInfo(app.getPackageName(), 0).lastUpdateTime;
                android.content.SharedPreferences done = app.getSharedPreferences("exercise-media", Context.MODE_PRIVATE);
                if (done.getLong("bundled", 0) == installed) return;
                try (ZipInputStream zip = new ZipInputStream(new java.io.BufferedInputStream(app.getAssets().open(BUNDLED)))) {
                    added = readStream(zip, directory);
                }
                done.edit().putLong("bundled", installed).apply();
            } catch (IOException | RuntimeException | android.content.pm.PackageManager.NameNotFoundException ignored) {
                // Left unmarked: the next start tries again, keeping the GIFs already saved.
            }
            finished.accept(added);
        });
    }

    /** Saves the GIFs of a ZIP read front to back that {@code directory} lacks. Returns how many were added. */
    static int readStream(ZipInputStream zip, File directory) throws IOException {
        int added = 0, count = 0;
        for (ZipEntry entry; (entry = zip.getNextEntry()) != null; ) {
            String name = archiveGifName(entry.getName());
            if (entry.isDirectory() || name == null) continue;
            if (++count > MAX_GIFS) throw new IOException("素材包超过允许数量");
            if (new File(directory, name).isFile()) continue;
            saveGif(directory, name, zip);
            added++;
        }
        return added;
    }

    List<String> files() {
        String[] names = directory.list((dir, name) -> FILE_NAME.matcher(name).matches());
        if (names == null) return Collections.emptyList();
        Arrays.sort(names);
        return Arrays.asList(names);
    }

    private void importArchive(Uri uri) throws IOException {
        File archive = File.createTempFile("exercise-import-", ".zip", app.getCacheDir());
        try {
            try (InputStream in = app.getContentResolver().openInputStream(uri);
                 OutputStream out = new FileOutputStream(archive)) {
                if (in == null) throw new IOException("无法打开素材文件");
                copyWithinLimit(in, out, MAX_ARCHIVE);
            }
            readArchive(archive);
        } finally {
            Files.deleteIfExists(archive.toPath());
        }
    }

    private void readArchive(File archive) throws IOException {
        int count = 0;
        int bytes = 0;
        try (ZipFile zip = new ZipFile(archive)) {
            Enumeration<? extends ZipEntry> entries = zip.entries();
            while (entries.hasMoreElements()) {
                ZipEntry entry = entries.nextElement();
                String name = archiveGifName(entry.getName());
                if (entry.isDirectory() || name == null) continue;
                long size = entry.getSize();
                if (++count > MAX_GIFS || size < 6 || size > MAX_GIF || size > MAX_ARCHIVE - bytes) {
                    throw new IOException("素材包超过允许大小或格式不正确");
                }
                bytes += (int) size;
                if (new File(directory, name).isFile()) continue;
                try (InputStream in = zip.getInputStream(entry)) { saveGif(directory, name, in); }
            }
        }
        if (count == 0) throw new IOException("未找到以动作编号命名的 GIF");
    }

    static String archiveGifName(String entry) {
        String name = entry.startsWith("media/") ? entry.substring("media/".length()) : entry;
        return FILE_NAME.matcher(name).matches() ? name : null;
    }

    private static void saveGif(File directory, String name, InputStream in) throws IOException {
        Files.createDirectories(directory.toPath());
        File temp = File.createTempFile("gif-", ".partial", directory);
        try {
            try (OutputStream out = new FileOutputStream(temp)) {
                copyWithinLimit(in, out, MAX_GIF);
            }
            try (InputStream saved = new FileInputStream(temp)) {
                byte[] signature = new byte[6];
                if (saved.read(signature) != signature.length || !isGif(signature)) {
                    throw new IOException("素材不是有效的 GIF");
                }
            }
            // The WebView only sees complete files. Existing saved GIFs are left in place.
            Files.move(temp.toPath(), new File(directory, name).toPath(), StandardCopyOption.ATOMIC_MOVE);
        } finally {
            Files.deleteIfExists(temp.toPath());
        }
    }

    private static boolean isGif(byte[] s) {
        return s[0] == 'G' && s[1] == 'I' && s[2] == 'F' && s[3] == '8'
                && (s[4] == '7' || s[4] == '9') && s[5] == 'a';
    }

    private static void copyWithinLimit(InputStream in, OutputStream out, int limit) throws IOException {
        byte[] buffer = new byte[16 * 1024];
        int count;
        while ((count = in.read(buffer)) != -1) {
            if (count > limit) throw new IOException("素材超过允许大小");
            out.write(buffer, 0, count);
            limit -= count;
        }
    }

    WebResourceResponse response(Uri url) {
        if (!"https".equals(url.getScheme()) || !HOST.equals(url.getHost())) return null;
        String path = url.getPath();
        if (path != null && path.startsWith(PATH)) {
            String name = path.substring(PATH.length());
            if (FILE_NAME.matcher(name).matches()) {
                try { return new WebResourceResponse("image/gif", null, new FileInputStream(new File(directory, name))); }
                catch (IOException ignored) { /* Return a local 404. */ }
            }
        }
        return new WebResourceResponse("text/plain", "UTF-8", 404, "Not Found", Collections.emptyMap(),
                new ByteArrayInputStream(new byte[0]));
    }
}
