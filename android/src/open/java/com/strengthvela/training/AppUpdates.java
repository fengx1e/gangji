package com.strengthvela.training;

import android.app.DownloadManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.net.Uri;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import org.json.JSONException;
import org.json.JSONObject;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.function.BooleanSupplier;
import java.util.function.Consumer;

/** All preferences, network and file operations run on one queue, including across activity recreation. */
final class AppUpdates {
    static final String CHANNEL = "open";
    private static final ExecutorService IO = Executors.newSingleThreadExecutor();
    private static final long DAY = 86_400_000L;
    private final Handler main = new Handler(Looper.getMainLooper());
    private final MainActivity activity;
    private final String installed;
    private final BooleanSupplier training;
    private final Consumer<JSONObject> emit;
    private final SharedPreferences prefs;
    private final ApkDownload download;
    private boolean visible;
    private int installRequest;
    private final Runnable poll = () -> submit("poll");

    AppUpdates(MainActivity activity, String version, BooleanSupplier training, Consumer<JSONObject> emit) {
        this.activity = activity;
        installed = version;
        this.training = training;
        this.emit = emit;
        Context app = activity.getApplicationContext();
        prefs = app.getSharedPreferences("phone-updates", Context.MODE_PRIVATE);
        download = new ApkDownload(app, prefs);
    }

    void resume() {
        visible = true;
        submit(training.getAsBoolean() ? "status" : "resume");
    }

    void stop() {
        visible = false;
        installRequest++;
        main.removeCallbacks(poll);
    }

    void command(String op) {
        if (!visible) return;
        if ("cancel".equals(op) || "install".equals(op) || "dismiss".equals(op)) installRequest++;
        switch (op) {
            case "page" -> launch(new Intent(Intent.ACTION_VIEW, Uri.parse(PhoneRelease.PAGE)));
            case "permission" -> {
                if (!training.getAsBoolean()) launch(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                        Uri.fromParts("package", activity.getPackageName(), null)));
            }
            case "install" -> { if (!training.getAsBoolean()) submit(op); }
            case "useFull", "useDelta", "status", "check", "enable", "disable", "skip", "cancel", "download", "metered",
                    "alternate", "alternateMetered" -> submit(op);
            default -> { }
        }
    }

    private void launch(Intent intent) {
        try { activity.startActivity(intent); }
        catch (RuntimeException unavailable) { submit("unavailable"); }
    }

    private void submit(String op) {
        main.removeCallbacks(poll);
        int request = installRequest;
        IO.execute(() -> {
            try { handle(op, request); }
            catch (Exception unavailable) { publish("service", null, 0, false); }
        });
    }

    private boolean auto() { return prefs.getBoolean("auto", true); }
    private boolean allowed() { return activity.getPackageManager().canRequestPackageInstalls(); }

    private void publish(String phase, PhoneRelease release, long bytes, boolean prompt) {
        JSONObject state = Wire.object("phase",phase, "auto",auto(), "bytes",bytes,
                "alternate",prefs.getBoolean("alternate",false), "checked",prefs.getLong("checked",0));
        if (release != null) {
            Wire.put(state,"version",release.version);
            Wire.put(state,"size",download.bytes(release));
            Wire.put(state,"fullSize",release.size);
            Wire.put(state,"delta",download.delta(release));
            Wire.put(state,"patchSize",release.patchSize);
            Wire.put(state,"notes",release.notes);
            boolean skipped = release.version.equals(prefs.getString("skip",""));
            Wire.put(state,"skipped",skipped && download.id() < 0);
            Wire.put(state,"prompt",prompt && auto() && !skipped);
        }
        main.post(() -> {
            if (!visible || activity.isDestroyed()) return;
            emit.accept(state);
            main.removeCallbacks(poll);
            if ("downloading".equals(phase) || "waiting".equals(phase))
                main.postDelayed(poll, "waiting".equals(phase) ? 3000 : 900);
        });
    }

    private PhoneRelease cached() {
        String stored = prefs.getString("release", "");
        if (stored.isEmpty() && download.id() < 0) return null;
        try {
            PhoneRelease release = PhoneRelease.restore(stored);
            if (PhoneRelease.newer(release.version, installed)) return release;
        } catch (JSONException ignored) { /* Discard corrupt or obsolete state. */ }
        download.remove();
        prefs.edit().remove("release").remove("skip").remove("attempt").remove("full").remove("alternate").apply();
        return null;
    }

    private void handle(String op, int request) throws Exception {
        PhoneRelease release = cached();
        long task = download.id();
        if ("enable".equals(op) || "disable".equals(op)) prefs.edit().putBoolean("auto","enable".equals(op)).apply();
        if ("unavailable".equals(op)) { publish("unavailable",release,0,false); return; }
        if ("skip".equals(op) && release != null) prefs.edit().putString("skip",release.version).apply();
        if ("cancel".equals(op)) {
            download.remove();
            publish(release == null ? "idle" : "available",release,0,false);
            return;
        }
        if (task >= 0 && release != null) {
            track(release,task,"install".equals(op),request);
            return;
        }
        if ("poll".equals(op)) return;
        if (release != null && release.hasPatch() && ("useFull".equals(op) || "useDelta".equals(op))) {
            prefs.edit().putBoolean("full","useFull".equals(op)).apply();
            publish("available",release,0,false);
            return;
        }
        boolean manual = "check".equals(op);
        long now = System.currentTimeMillis();
        long last = prefs.getLong("attempt",0);
        if (manual || ("resume".equals(op) && auto() && (now < last || now - last >= DAY))) {
            prefs.edit().putLong("attempt",now).apply();
            publish("checking",release,0,false);
            PhoneRelease latest;
            try { latest = PhoneRelease.latest(installed,download.base()); }
            catch (Exception failed) {
                publish("offline", release,0,false);
                return;
            }
            prefs.edit().putLong("checked",now).apply();
            release = PhoneRelease.newer(latest.version,installed) ? latest : null;
            prefs.edit().putString("release",release == null ? "" : release.json().toString())
                    .remove("full").remove("alternate").apply();
            publish(release == null ? "current" : "available",release,0,!manual);
            return;
        }
        if (release != null && ("download".equals(op) || "metered".equals(op) ||
                "alternate".equals(op) || "alternateMetered".equals(op))) {
            boolean alternate = op.startsWith("alternate");
            boolean allowMetered = "metered".equals(op) || "alternateMetered".equals(op);
            ConnectivityManager cm = activity.getSystemService(ConnectivityManager.class);
            if (!allowMetered && (cm == null || cm.isActiveNetworkMetered())) {
                publish(alternate ? "confirmAlternate" : "confirmMetered",release,0,false);
                return;
            }
            String problem = download.enqueue(release,allowMetered,alternate);
            publish(problem.isEmpty() ? "downloading" : problem,release,0,false);
            return;
        }
        publish(release != null ? "available" : prefs.contains("checked") ? "current" : "idle",release,0,false);
    }

    private void track(PhoneRelease release, long task, boolean install, int request) throws Exception {
        ApkDownload.Progress p = download.progress(task);
        if (p.status == DownloadManager.STATUS_FAILED || p.bytes > download.bytes(release)) {
            download.remove();
            publish(p.reason == DownloadManager.ERROR_INSUFFICIENT_SPACE ? "space" : "transfer",release,0,false);
        } else if (p.status != DownloadManager.STATUS_SUCCESSFUL) {
            publish(p.status == DownloadManager.STATUS_PAUSED ? "waiting" : "downloading",release,p.bytes,false);
        } else {
            publish("verifying",release,download.bytes(release),false);
            Uri uri;
            try { uri = download.verify(release,task); }
            catch (Exception invalid) { uri = null; }
            if (uri == null) {
                download.remove();
                publish(download.delta(release) ? "patchInvalid" : "invalid",release,0,false);
                return;
            }
            boolean permitted = allowed();
            publish(permitted ? "ready" : "permission",release,download.bytes(release),false);
            Uri verified = uri;
            if (install && permitted) main.post(() -> {
                if (!visible || request != installRequest || activity.isDestroyed() || training.getAsBoolean() || download.id() != task) return;
                launch(new Intent(Intent.ACTION_VIEW)
                        .setDataAndType(verified,"application/vnd.android.package-archive")
                        .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION));
            });
        }
    }
}
