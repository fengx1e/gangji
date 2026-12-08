package com.strengthvela.training;

import android.content.ContentResolver;
import android.content.Context;
import android.database.Cursor;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Matrix;
import android.media.ExifInterface;
import android.net.Uri;
import android.provider.MediaStore;
import android.webkit.WebResourceResponse;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.text.ParseException;
import java.text.SimpleDateFormat;
import java.util.Collections;
import java.util.Locale;
import java.util.regex.Pattern;

/*
 * The framework ExifInterface is used on purpose: its known parsing bugs predate Android 7, and minSdk is 26,
 * so the androidx copy would only add a dependency.
 */
/**
 * Progress photos for the photo wall. They stay in the app's private files/photos folder, are re-encoded
 * without EXIF (so no location leaves with them), and are never part of the JSON backup or ChatGPT sync.
 * Each photo has a full image (long edge ≤ 2560 px) and a thumbnail (≤ 480 px); index.json lists them.
 */
@android.annotation.SuppressLint("ExifInterface")
final class ProgressPhotos {
    interface Source { InputStream open() throws IOException; }

    static final int FULL_EDGE = 2560;
    static final int THUMB_EDGE = 480;
    static final int MAX_PHOTOS = 2000;
    private static final String HOST = "appassets.androidplatform.net";
    private static final String PATH = "/photos/";
    private static final Pattern ID = Pattern.compile("p[0-9]{13}-[0-9a-f]{6}");
    private static final Pattern FILE = Pattern.compile("(p[0-9]{13}-[0-9a-f]{6})(-t)?\\.jpg");
    private static final SecureRandom RANDOM = new SecureRandom();

    private final File dir;
    private final File index;

    ProgressPhotos(Context context) {
        dir = new File(context.getFilesDir(), "photos");
        index = new File(dir, "index.json");
    }

    static boolean validId(String id) { return id != null && ID.matcher(id).matches(); }

    static String newId(long takenAt) {
        return "p" + String.format(Locale.ROOT, "%013d", Math.max(0, Math.min(takenAt, 9_999_999_999_999L)))
                + "-" + String.format(Locale.ROOT, "%06x", RANDOM.nextInt(1 << 24));
    }

    /** EXIF "yyyy:MM:dd HH:mm:ss" in the phone's time zone; 0 when missing or malformed. */
    static long exifTime(String value) {
        if (value == null || !value.matches("\\d{4}:\\d{2}:\\d{2} \\d{2}:\\d{2}:\\d{2}.*")) return 0;
        SimpleDateFormat format = new SimpleDateFormat("yyyy:MM:dd HH:mm:ss", Locale.ROOT);
        format.setLenient(false);
        try {
            long t = format.parse(value.substring(0, 19)).getTime();
            return t > 0 ? t : 0;
        } catch (ParseException ignored) {
            return 0;
        }
    }

    /** Largest power-of-two subsampling that still leaves the long edge at least `edge` pixels. */
    static int sampleSize(int width, int height, int edge) {
        int sample = 1;
        while (Math.max(width, height) / (sample * 2) >= edge) sample *= 2;
        return sample;
    }

    synchronized JSONArray list() {
        if (!index.isFile()) return new JSONArray();
        try {
            JSONArray saved = new JSONArray(new String(java.nio.file.Files.readAllBytes(index.toPath()), StandardCharsets.UTF_8));
            JSONArray out = new JSONArray();
            for (int i = 0; i < saved.length(); i++) {
                JSONObject item = saved.optJSONObject(i);
                if (item != null && validId(item.optString("id")) && new File(dir, item.optString("id") + ".jpg").isFile()) out.put(item);
            }
            return out;
        } catch (IOException | JSONException broken) {
            return new JSONArray();
        }
    }

    int count() { return list().length(); }

    /** Adds a photo read from `source`; `takenAt` 0 means: use the EXIF date, then `fallback`. */
    JSONObject add(Source source, long takenAt, long fallback) throws IOException {
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        try (InputStream in = source.open()) { BitmapFactory.decodeStream(in, null, bounds); }
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) throw new IOException("not an image");

        int orientation = ExifInterface.ORIENTATION_NORMAL;
        long exifAt = 0;
        try (InputStream in = source.open()) {
            ExifInterface exif = new ExifInterface(in);
            orientation = exif.getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
            exifAt = exifTime(exif.getAttribute(ExifInterface.TAG_DATETIME_ORIGINAL));
            if (exifAt == 0) exifAt = exifTime(exif.getAttribute(ExifInterface.TAG_DATETIME));
        } catch (IOException | RuntimeException noExif) { /* Keep the defaults. */ }

        BitmapFactory.Options options = new BitmapFactory.Options();
        options.inSampleSize = sampleSize(bounds.outWidth, bounds.outHeight, FULL_EDGE);
        Bitmap decoded;
        try (InputStream in = source.open()) { decoded = BitmapFactory.decodeStream(in, null, options); }
        if (decoded == null) throw new IOException("not an image");
        Bitmap full = upright(scaled(decoded, FULL_EDGE, true), orientation);
        // The full image is still written below, so the thumbnail must not recycle it.
        Bitmap thumb = scaled(full, THUMB_EDGE, false);

        long at = takenAt > 0 ? takenAt : exifAt > 0 ? exifAt : fallback;
        String id = newId(at);
        synchronized (this) {
            if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("no photo folder");
            JSONArray items = list();
            if (items.length() >= MAX_PHOTOS) throw new IOException("photo wall is full");
            write(new File(dir, id + ".jpg"), full, 90);
            write(new File(dir, id + "-t.jpg"), thumb, 82);
            JSONObject item = Wire.object("id", id, "takenAt", at, "w", full.getWidth(), "h", full.getHeight(),
                    "addedAt", System.currentTimeMillis());
            items.put(item);
            save(items);
            if (thumb != full) thumb.recycle();
            full.recycle();
            return item;
        }
    }

    JSONObject addUri(ContentResolver resolver, Uri uri) throws IOException {
        return add(() -> {
            InputStream in = resolver.openInputStream(uri);
            if (in == null) throw new IOException("unreadable");
            return in;
        }, 0, dateTaken(resolver, uri));
    }

    /** MediaStore's date taken, then the picker's modified date, then now. */
    private static long dateTaken(ContentResolver resolver, Uri uri) {
        for (String column : new String[]{MediaStore.Images.ImageColumns.DATE_TAKEN, MediaStore.MediaColumns.DATE_MODIFIED}) {
            try (Cursor cursor = resolver.query(uri, new String[]{column}, null, null, null)) {
                if (cursor != null && cursor.moveToFirst() && !cursor.isNull(0)) {
                    long value = cursor.getLong(0);
                    if (column.equals(MediaStore.MediaColumns.DATE_MODIFIED)) value *= 1000;
                    if (value > 0) return value;
                }
            } catch (RuntimeException unsupported) { /* Try the next column. */ }
        }
        return System.currentTimeMillis();
    }

    synchronized boolean delete(String id) {
        if (!validId(id)) return false;
        JSONArray items = list(), kept = new JSONArray();
        boolean found = false;
        for (int i = 0; i < items.length(); i++) {
            JSONObject item = items.optJSONObject(i);
            if (id.equals(item.optString("id"))) found = true;
            else kept.put(item);
        }
        if (!found) return false;
        try { save(kept); } catch (IOException failed) { return false; }
        new File(dir, id + ".jpg").delete();
        new File(dir, id + "-t.jpg").delete();
        return true;
    }

    WebResourceResponse response(Uri url) {
        if (!"https".equals(url.getScheme()) || !HOST.equals(url.getHost())) return null;
        String path = url.getPath();
        if (path == null || !path.startsWith(PATH)) return null;
        String name = path.substring(PATH.length());
        if (FILE.matcher(name).matches()) {
            try {
                WebResourceResponse response = new WebResourceResponse("image/jpeg", null, new FileInputStream(new File(dir, name)));
                response.setResponseHeaders(Collections.singletonMap("Cache-Control", "private, max-age=31536000, immutable"));
                return response;
            } catch (IOException ignored) { /* Fall through to a local 404. */ }
        }
        return new WebResourceResponse("text/plain", "UTF-8", 404, "Not Found", Collections.emptyMap(),
                new ByteArrayInputStream(new byte[0]));
    }

    private void save(JSONArray items) throws IOException {
        File temp = new File(dir, "index.json.tmp");
        try (FileOutputStream out = new FileOutputStream(temp)) {
            out.write(items.toString().getBytes(StandardCharsets.UTF_8));
            out.getFD().sync();
        }
        if (!temp.renameTo(index)) throw new IOException("index not saved");
    }

    private static void write(File file, Bitmap bitmap, int quality) throws IOException {
        try (FileOutputStream out = new FileOutputStream(file)) {
            if (!bitmap.compress(Bitmap.CompressFormat.JPEG, quality, out)) throw new IOException("encode failed");
            out.getFD().sync();
        }
    }

    /** Scales down to `edge` on the long side; `recycleSource` frees the original once it is replaced. */
    private static Bitmap scaled(Bitmap source, int edge, boolean recycleSource) {
        int longEdge = Math.max(source.getWidth(), source.getHeight());
        if (longEdge <= edge) return source;
        float ratio = edge / (float) longEdge;
        Bitmap out = Bitmap.createScaledBitmap(source, Math.max(1, Math.round(source.getWidth() * ratio)),
                Math.max(1, Math.round(source.getHeight() * ratio)), true);
        if (recycleSource && out != source) source.recycle();
        return out;
    }

    private static Bitmap upright(Bitmap source, int orientation) {
        Matrix m = new Matrix();
        switch (orientation) {
            case ExifInterface.ORIENTATION_ROTATE_90 -> m.postRotate(90);
            case ExifInterface.ORIENTATION_ROTATE_180 -> m.postRotate(180);
            case ExifInterface.ORIENTATION_ROTATE_270 -> m.postRotate(270);
            case ExifInterface.ORIENTATION_FLIP_HORIZONTAL -> m.postScale(-1, 1);
            case ExifInterface.ORIENTATION_FLIP_VERTICAL -> m.postScale(1, -1);
            case ExifInterface.ORIENTATION_TRANSPOSE -> { m.postRotate(90); m.postScale(-1, 1); }
            case ExifInterface.ORIENTATION_TRANSVERSE -> { m.postRotate(270); m.postScale(-1, 1); }
            default -> { return source; }
        }
        Bitmap out = Bitmap.createBitmap(source, 0, 0, source.getWidth(), source.getHeight(), m, true);
        if (out != source) source.recycle();
        return out;
    }
}
