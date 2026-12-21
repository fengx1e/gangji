package com.strengthvela.training;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.media.ExifInterface;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import android.webkit.WebResourceResponse;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.RandomAccessFile;
import java.util.Arrays;
import java.util.Collections;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * One picture or short clip per custom exercise, chosen from the gallery or taken with the camera.
 * Files live in the app's private files/custom-media folder as {@code <key>-<stamp>.<ext>} (the stamp changes on
 * every replacement, so the WebView's immutable cache never shows an old file). Whatever comes in ends up square, in
 * one of two formats: still pictures as a 720 px JPEG without EXIF; videos of any kind the phone decodes, and animated
 * GIFs, as a 720 px H.264 MP4 for the detail view plus a 360 px {@code -small.mp4} that plays in the lists (see
 * VideoTranscoder), both with the index first so they start at once. If a conversion fails, an MP4, WEBM or GIF is
 * kept as it came. Like progress photos, they never enter the JSON backup or ChatGPT sync. Videos get a
 * {@code -poster.jpg} frame shown until they play.
 */
final class CustomMedia {
    interface Source { InputStream open() throws IOException; }

    /** Turns moving pictures into the one stored format; replaced in tests, which run without Android codecs. */
    interface Converter {
        void video(File input, File output, int edge, int bitRate) throws IOException;

        /** False for a GIF with a single frame. */
        boolean gif(File input, File output, int edge, int bitRate) throws IOException;
    }

    static final Converter CODECS = new Converter() {
        @Override public void video(File input, File output, int edge, int bitRate) throws IOException {
            VideoTranscoder.video(input, output, edge, bitRate);
        }

        @Override public boolean gif(File input, File output, int edge, int bitRate) throws IOException {
            return VideoTranscoder.gif(input, output, edge, bitRate);
        }
    };

    /** The detail view's clip: the catalog's size, at a rate that keeps 30 s near 4.5 MB. */
    static final int EDGE = 720;
    static final int BIT_RATE = 1_200_000;
    /** The lists' clip: small enough for several to play at once. */
    static final int SMALL_EDGE = 360;
    static final int SMALL_BIT_RATE = 400_000;

    /** What was kept: its kind, and why it was kept unconverted (null when the conversion worked or none was needed). */
    record Saved(Kind kind, String unconverted) {}

    static final long MAX_GIF = 20L << 20;
    /** A source video may be large (a 4K clip); only its first VideoTranscoder.MAX_US are converted. */
    static final long MAX_SOURCE_VIDEO = 500L << 20;
    /** An unconverted video kept as it came. */
    static final long MAX_VIDEO = 80L << 20;
    static final long MAX_PICTURE = 30L << 20;
    static final int POSTER_EDGE = 360;
    private static final String HOST = "appassets.androidplatform.net";
    static final String PATH = "/custom-media/";
    private static final Pattern KEY = Pattern.compile("cx_(?:[0-9a-f]{8}|[0-9a-f]{32})");
    static final Pattern FILE = Pattern.compile("(cx_(?:[0-9a-f]{8}|[0-9a-f]{32}))-([0-9]{13})(-poster|-small)?\\.(jpg|gif|mp4|webm)");
    private static final Pattern RANGE = Pattern.compile("bytes=(\\d*)-(\\d*)");

    enum Kind { GIF, PICTURE, MP4, WEBM }

    private final File dir;
    private final Converter converter;

    CustomMedia(Context context) { this(new File(context.getFilesDir(), "custom-media"), CODECS); }

    CustomMedia(File dir, Converter converter) {
        this.dir = dir;
        this.converter = converter;
    }

    static boolean validKey(String key) { return key != null && KEY.matcher(key).matches(); }

    /** What the first bytes say the file is; null when it is none of the kinds we keep. */
    static Kind sniff(byte[] head) {
        if (head == null || head.length < 12) return null;
        if (head[0] == 'G' && head[1] == 'I' && head[2] == 'F' && head[3] == '8') return Kind.GIF;
        if (head[4] == 'f' && head[5] == 't' && head[6] == 'y' && head[7] == 'p') {
            // HEIC/AVIF stills share the ISO box layout with MP4 and QuickTime: tell them apart by brand.
            String brand = new String(head, 8, 4, java.nio.charset.StandardCharsets.US_ASCII);
            return brand.startsWith("hei") || brand.startsWith("hev") || brand.startsWith("mif") || brand.startsWith("avi")
                    ? Kind.PICTURE : Kind.MP4;
        }
        if ((head[0] & 0xFF) == 0x1A && (head[1] & 0xFF) == 0x45 && (head[2] & 0xFF) == 0xDF && (head[3] & 0xFF) == 0xA3) return Kind.WEBM;
        if ((head[0] & 0xFF) == 0xFF && (head[1] & 0xFF) == 0xD8) return Kind.PICTURE;
        if ((head[0] & 0xFF) == 0x89 && head[1] == 'P' && head[2] == 'N' && head[3] == 'G') return Kind.PICTURE;
        if (head[0] == 'R' && head[1] == 'I' && head[2] == 'F' && head[3] == 'F' && head[8] == 'W' && head[9] == 'E' && head[10] == 'B' && head[11] == 'P') return Kind.PICTURE;
        return null;
    }

    static String extension(Kind kind) {
        return switch (kind) { case GIF -> "gif"; case PICTURE -> "jpg"; case MP4 -> "mp4"; case WEBM -> "webm"; };
    }

    static String mime(String ext) {
        return switch (ext) { case "gif" -> "image/gif"; case "mp4" -> "video/mp4"; case "webm" -> "video/webm"; default -> "image/jpeg"; };
    }

    /** {@code {key: {file, type: image|video, poster?, small?}}}, newest file per key. */
    synchronized JSONObject list() {
        Map<String, String> main = new HashMap<>(), posters = new HashMap<>(), smalls = new HashMap<>();
        String[] names = dir.list();
        if (names != null) {
            Arrays.sort(names);
            for (String name : names) {
                Matcher m = FILE.matcher(name);
                if (!m.matches()) continue;
                String extra = m.group(3);
                (extra == null ? main : extra.equals("-poster") ? posters : smalls).put(m.group(1), name);
            }
        }
        JSONObject out = new JSONObject();
        try {
            for (Map.Entry<String, String> entry : main.entrySet()) {
                String file = entry.getValue(), ext = file.substring(file.lastIndexOf('.') + 1);
                boolean video = ext.equals("mp4") || ext.equals("webm");
                JSONObject item = Wire.object("file", file, "type", video ? "video" : "image");
                String poster = posters.get(entry.getKey());
                String stem = file.substring(0, file.lastIndexOf('.')), small = smalls.get(entry.getKey());
                if (video && poster != null && poster.startsWith(stem)) Wire.put(item, "poster", poster);
                if (video && small != null && small.startsWith(stem)) Wire.put(item, "small", small);
                out.put(entry.getKey(), item);
            }
        } catch (JSONException ignored) { /* Keys are validated above. */ }
        return out;
    }

    /** Stores what `source` holds for `key`, replacing its earlier file. */
    Saved save(String key, Source source) throws IOException {
        if (!validKey(key)) throw new IOException("bad key");
        byte[] head = new byte[16];
        int read = 0;
        try (InputStream in = source.open()) {
            for (int n; read < head.length && (n = in.read(head, read, head.length - read)) > 0; ) read += n;
        }
        Kind kind = sniff(read < head.length ? Arrays.copyOf(head, read) : head);
        if (kind == null) throw new IOException("不支持的格式");
        if (!dir.isDirectory() && !dir.mkdirs()) throw new IOException("no media folder");
        String stem = key + "-" + String.format(Locale.ROOT, "%013d", System.currentTimeMillis());
        File temp = new File(dir, stem + ".tmp"), original = new File(dir, stem + ".src.tmp"), small = new File(dir, stem + ".small.tmp");
        Kind kept = kind;
        String unconverted = null;
        try {
            if (kind == Kind.PICTURE) {
                writePicture(source, temp);
            } else {
                copy(source, original, kind == Kind.GIF ? MAX_GIF : MAX_SOURCE_VIDEO);
                try {
                    if (kind != Kind.GIF) {
                        converter.video(original, temp, EDGE, BIT_RATE);
                        kept = Kind.MP4;
                    } else if (converter.gif(original, temp, EDGE, BIT_RATE)) {
                        kept = Kind.MP4;
                    } else {
                        File copy = original;
                        writePicture(() -> new FileInputStream(copy), temp);
                        kept = Kind.PICTURE;
                    }
                } catch (IOException | RuntimeException failed) {
                    // Keep what came in when it plays as it is; a video too large to keep whole is refused.
                    if (kind != Kind.GIF && original.length() > MAX_VIDEO) throw new IOException("这个视频无法转换：" + reason(failed), failed);
                    unconverted = reason(failed);
                    kept = kind;
                    if (!original.renameTo(temp)) throw new IOException("not saved");
                }
            }
            if (kept == Kind.MP4) faststart(temp);
            File target = new File(dir, stem + "." + extension(kept));
            if (!temp.renameTo(target)) throw new IOException("not saved");
            File list = new File(dir, stem + "-small.mp4");
            if (kept == Kind.MP4 && unconverted == null) writeSmall(target, list, small);
            if (kept == Kind.MP4 || kept == Kind.WEBM) writePoster(list.isFile() ? list : target, new File(dir, stem + "-poster.jpg"));
        } finally {
            temp.delete();
            original.delete();
            small.delete();
        }
        removeExcept(key, stem);
        return new Saved(kept, unconverted);
    }

    /** The lists' copy of a converted clip; without it the lists show the poster. */
    private void writeSmall(File clip, File target, File temp) {
        try {
            converter.video(clip, temp, SMALL_EDGE, SMALL_BIT_RATE);
            faststart(temp);
            if (!temp.renameTo(target)) target.delete();
        } catch (IOException | RuntimeException ignored) {
            temp.delete();
        }
    }

    /** Index first; a file it cannot rearrange still plays, after reading its end. */
    private static void faststart(File clip) {
        try { FastStart.apply(clip); } catch (IOException | RuntimeException ignored) { /* Plays as it is. */ }
    }

    /**
     * Brings demos saved by older versions to the current form (square, converted, with a list copy). Runs once;
     * a demo that cannot be converted stays as it is. Returns how many were redone.
     */
    int upgrade(File marker) {
        if (marker.isFile()) return 0;
        int redone = 0;
        JSONObject items = list();
        for (java.util.Iterator<String> keys = items.keys(); keys.hasNext(); ) {
            String key = keys.next();
            JSONObject item = items.optJSONObject(key);
            if (item == null || !needsUpgrade(item)) continue;
            File file = new File(dir, item.optString("file"));
            try {
                save(key, () -> new FileInputStream(file));
                redone++;
            } catch (IOException | RuntimeException | OutOfMemoryError ignored) { /* Kept as it was. */ }
        }
        try {
            if (!dir.isDirectory()) dir.mkdirs();
            new FileOutputStream(marker).close();
        } catch (IOException ignored) { /* Tried again next start. */ }
        return redone;
    }

    private boolean needsUpgrade(JSONObject item) {
        String file = item.optString("file");
        if (!file.endsWith(".jpg")) return !(file.endsWith(".mp4") && item.has("small"));
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        BitmapFactory.decodeFile(new File(dir, file).getPath(), bounds);
        return bounds.outWidth != bounds.outHeight || bounds.outWidth > EDGE;
    }

    private static String reason(Throwable failed) {
        return failed.getMessage() == null ? failed.getClass().getSimpleName() : failed.getMessage();
    }

    synchronized void remove(String key) { if (validKey(key)) removeExcept(key, null); }

    private synchronized void removeExcept(String key, String keepStem) {
        String[] names = dir.list();
        if (names == null) return;
        for (String name : names) {
            Matcher m = FILE.matcher(name);
            boolean stale = m.matches() && m.group(1).equals(key) && (keepStem == null || !name.startsWith(keepStem));
            boolean leftover = name.startsWith(key + "-") && name.endsWith(".tmp") && (keepStem == null || !name.startsWith(keepStem + "."));
            if (stale || leftover) new File(dir, name).delete();
        }
    }

    private static void copy(Source source, File target, long limit) throws IOException {
        long total = 0;
        byte[] buffer = new byte[64 << 10];
        try (InputStream in = source.open(); FileOutputStream out = new FileOutputStream(target)) {
            for (int n; (n = in.read(buffer)) > 0; ) {
                total += n;
                if (total > limit) throw new IOException("文件太大（上限 " + (limit >> 20) + " MB）");
                out.write(buffer, 0, n);
            }
            out.getFD().sync();
        }
    }

    /** Decodes, turns upright, cuts the centre square, scales it to at most EDGE and writes a JPEG without EXIF. */
    private static void writePicture(Source source, File target) throws IOException {
        BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        long size = 0;
        try (InputStream in = source.open()) {
            BitmapFactory.decodeStream(in, null, bounds);
        }
        try (InputStream in = source.open()) {
            byte[] buffer = new byte[64 << 10];
            for (int n; (n = in.read(buffer)) > 0 && size <= MAX_PICTURE; ) size += n;
        }
        if (size > MAX_PICTURE) throw new IOException("图片太大（上限 " + (MAX_PICTURE >> 20) + " MB）");
        if (bounds.outWidth <= 0 || bounds.outHeight <= 0) throw new IOException("不是可读的图片");
        int orientation = ExifInterface.ORIENTATION_NORMAL;
        try (InputStream in = source.open()) {
            orientation = new ExifInterface(in).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
        } catch (IOException | RuntimeException noExif) { /* Keep upright as is. */ }
        BitmapFactory.Options options = new BitmapFactory.Options();
        int shortSide = Math.min(bounds.outWidth, bounds.outHeight);
        options.inSampleSize = ProgressPhotos.sampleSize(shortSide, shortSide, EDGE);
        Bitmap decoded;
        try (InputStream in = source.open()) { decoded = BitmapFactory.decodeStream(in, null, options); }
        if (decoded == null) throw new IOException("不是可读的图片");
        Bitmap picture = ProgressPhotos.scaled(centreSquare(ProgressPhotos.upright(decoded, orientation)), EDGE, true);
        try (FileOutputStream out = new FileOutputStream(target)) {
            if (!picture.compress(Bitmap.CompressFormat.JPEG, 88, out)) throw new IOException("encode failed");
            out.getFD().sync();
        } finally {
            picture.recycle();
        }
    }

    private static Bitmap centreSquare(Bitmap source) {
        int side = Math.min(source.getWidth(), source.getHeight());
        if (source.getWidth() == side && source.getHeight() == side) return source;
        Bitmap square = Bitmap.createBitmap(source, (source.getWidth() - side) / 2, (source.getHeight() - side) / 2, side, side);
        if (square != source) source.recycle();
        return square;
    }

    /** A still frame for thumbnails; a video without one still plays in the detail view. */
    private static void writePoster(File video, File target) {
        MediaMetadataRetriever retriever = null;
        try {
            retriever = new MediaMetadataRetriever();
            retriever.setDataSource(video.getAbsolutePath());
            Bitmap frame = retriever.getFrameAtTime(0, MediaMetadataRetriever.OPTION_CLOSEST_SYNC);
            if (frame == null) return;
            Bitmap small = ProgressPhotos.scaled(frame, POSTER_EDGE, true);
            try (FileOutputStream out = new FileOutputStream(target)) {
                small.compress(Bitmap.CompressFormat.JPEG, 82, out);
            } finally {
                small.recycle();
            }
        } catch (IOException | RuntimeException noFrame) {
            target.delete();
        } finally {
            try { if (retriever != null) retriever.release(); } catch (IOException | RuntimeException ignored) { /* Nothing to free. */ }
        }
    }

    /** Byte range from a Range header: {start, end} inclusive, clipped to `length`; null for the whole file. */
    static long[] range(String header, long length) {
        if (header == null || length <= 0) return null;
        Matcher m = RANGE.matcher(header.trim());
        if (!m.matches()) return null;
        String a = m.group(1), b = m.group(2);
        long start, end;
        if (a.isEmpty()) {
            if (b.isEmpty()) return null;
            long tail = Math.min(Long.parseLong(b), length);
            start = length - tail;
            end = length - 1;
        } else {
            start = Long.parseLong(a);
            end = b.isEmpty() ? length - 1 : Math.min(Long.parseLong(b), length - 1);
        }
        if (start >= length || start > end) return null;
        return new long[]{start, end};
    }

    WebResourceResponse response(Uri url, Map<String, String> headers) {
        if (!"https".equals(url.getScheme()) || !HOST.equals(url.getHost())) return null;
        String path = url.getPath();
        if (path == null || !path.startsWith(PATH)) return null;
        String name = path.substring(PATH.length());
        Matcher m = FILE.matcher(name);
        File file = new File(dir, name);
        if (m.matches() && file.isFile()) {
            try {
                String mime = mime(m.group(3) != null ? "jpg" : m.group(4));
                long length = file.length();
                Map<String, String> out = new HashMap<>();
                out.put("Cache-Control", "private, max-age=31536000, immutable");
                out.put("Accept-Ranges", "bytes");
                String header = null;
                if (headers != null) for (Map.Entry<String, String> h : headers.entrySet()) if ("range".equalsIgnoreCase(h.getKey())) header = h.getValue();
                long[] span = range(header, length);
                if (span == null) {
                    out.put("Content-Length", String.valueOf(length));
                    return new WebResourceResponse(mime, null, 200, "OK", out, new FileInputStream(file));
                }
                int count = (int) Math.min(span[1] - span[0] + 1, 4L << 20);
                byte[] bytes = new byte[count];
                try (RandomAccessFile raf = new RandomAccessFile(file, "r")) {
                    raf.seek(span[0]);
                    raf.readFully(bytes);
                }
                out.put("Content-Range", "bytes " + span[0] + "-" + (span[0] + count - 1) + "/" + length);
                out.put("Content-Length", String.valueOf(count));
                return new WebResourceResponse(mime, null, 206, "Partial Content", out, new ByteArrayInputStream(bytes));
            } catch (IOException ignored) { /* Fall through to a local 404. */ }
        }
        return new WebResourceResponse("text/plain", "UTF-8", 404, "Not Found", Collections.emptyMap(),
                new ByteArrayInputStream(new byte[0]));
    }
}
