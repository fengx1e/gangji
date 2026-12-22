package com.strengthvela.training;

import android.annotation.SuppressLint;
import android.app.DownloadManager;
import android.content.Context;
import android.content.SharedPreferences;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.Signature;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import java.io.File;
import java.io.IOException;
import java.util.Arrays;

/** DownloadManager owns retries and background transfer. The app only owns its recorded task. */
final class ApkDownload {
    private static final String DIR = "updates";
    private static final String FILE = "phone.apk";
    private final Context context;
    private final DownloadManager manager;
    private final SharedPreferences prefs;

    ApkDownload(Context context, SharedPreferences prefs) {
        this.context = context;
        manager = context.getSystemService(DownloadManager.class);
        this.prefs = prefs;
    }

    long id() { return prefs.getLong("download", -1); }

    File base() { return new File(context.getApplicationInfo().sourceDir); }

    boolean delta(PhoneRelease release) {
        return release.hasPatch() && !prefs.getBoolean("full",false);
    }

    long bytes(PhoneRelease release) { return delta(release) ? release.patchSize : release.size; }

    private File file(boolean delta) throws IOException {
        File dir = context.getExternalFilesDir(DIR);
        if (dir == null) throw new IOException("No storage");
        return new File(dir, delta ? "phone.lyd" : FILE);
    }

    String enqueue(PhoneRelease release, boolean metered, boolean alternate) throws IOException {
        if (id() >= 0) return "";
        boolean patch = delta(release);
        File target = file(patch);
        if (target.exists() && !target.delete()) return "storage";
        if (target.getParentFile().getUsableSpace() < bytes(release) + (64L << 20)) return "space";
        if (patch && context.getCacheDir().getUsableSpace() < release.size + release.patchSize + (64L << 20))
            return "space";
        DownloadManager.Request request = new DownloadManager.Request(Uri.parse(release.url(alternate,patch)))
                .setTitle("来硬的 " + release.version)
                .setMimeType(patch ? "application/octet-stream" : "application/vnd.android.package-archive")
                .setAllowedOverMetered(metered)
                .setAllowedOverRoaming(false)
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE)
                .setDestinationInExternalFilesDir(context, DIR, target.getName());
        request.addRequestHeader("User-Agent", "LaiYingDe-Android");
        long task = manager.enqueue(request);
        if (task < 0) return "transfer";
        if (!prefs.edit().putLong("download", task).putBoolean("alternate", alternate).commit()) {
            manager.remove(task);
            return "storage";
        }
        return "";
    }

    static final class Progress {
        final int status, reason;
        final long bytes;
        Progress(int status, int reason, long bytes) {
            this.status = status;
            this.reason = reason;
            this.bytes = bytes;
        }
    }

    Progress progress(long task) throws IOException {
        try (Cursor c = manager.query(new DownloadManager.Query().setFilterById(task))) {
            if (c == null) throw new IOException("Download service unavailable");
            if (!c.moveToFirst()) return new Progress(DownloadManager.STATUS_FAILED, 0, 0);
            return new Progress(c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_STATUS)),
                    c.getInt(c.getColumnIndexOrThrow(DownloadManager.COLUMN_REASON)),
                    c.getLong(c.getColumnIndexOrThrow(DownloadManager.COLUMN_BYTES_DOWNLOADED_SO_FAR)));
        }
    }

    void remove() {
        long task = id();
        if (task >= 0) manager.remove(task);
        prefs.edit().remove("download").apply();
        try {
            for (File old : new File[]{file(true),file(false)}) if (old.exists()) old.delete();
        } catch (IOException ignored) { /* An unavailable volume is checked again before enqueue. */ }
        File output = UpdateProvider.file(context);
        output.delete();
        new File(output.getPath() + ".part").delete();
    }

    /**
     * Android 9, 10 and early 13 builds read an APK file's certificates only when GET_SIGNATURES is set, and
     * otherwise leave signingInfo null. Ask for both, so a good download is not taken for a foreign signature.
     */
    @SuppressLint("InlinedApi")
    @SuppressWarnings("deprecation")
    static int signatureFlags(int sdk) {
        return sdk >= 28 ? PackageManager.GET_SIGNING_CERTIFICATES | PackageManager.GET_SIGNATURES
                : PackageManager.GET_SIGNATURES;
    }

    @SuppressWarnings("deprecation")
    private static Signature[] signers(PackageInfo info) {
        if (Build.VERSION.SDK_INT >= 28)
            return info.signingInfo == null ? null : info.signingInfo.getApkContentsSigners();
        return info.signatures;
    }

    @SuppressWarnings("deprecation")
    private static long code(PackageInfo info) {
        return Build.VERSION.SDK_INT >= 28 ? info.getLongVersionCode() : info.versionCode;
    }

    Uri verify(PhoneRelease release, long task) throws Exception {
        if (task != id()) return null;
        boolean patch = delta(release);
        File apk = patch ? UpdateProvider.file(context) : file(false);
        if (patch && !release.matches(apk)) {
            File input = file(true);
            if (input.length() != release.patchSize || !release.patchHash.equals(ApkDelta.sha(input))) return null;
            ApkDelta.apply(base(),input,apk,release.baseHash,release.sha256,release.size);
        } else if (!patch && !release.matches(apk)) return null;
        PackageManager pm = context.getPackageManager();
        int flags = signatureFlags(Build.VERSION.SDK_INT);
        PackageInfo installed = pm.getPackageInfo(context.getPackageName(), flags);
        PackageInfo next = pm.getPackageArchiveInfo(apk.getAbsolutePath(), flags);
        if (next == null || !context.getPackageName().equals(next.packageName)
                || !release.version.equals(next.versionName) || code(next) <= code(installed)) return null;
        Signature[] current = signers(installed);
        if (current == null || current.length == 0 || !Arrays.equals(current, signers(next))) return null;
        Uri uri = patch ? UpdateProvider.uri(context) : manager.getUriForDownloadedFile(task);
        return uri != null && "content".equals(uri.getScheme()) ? uri : null;
    }
}
