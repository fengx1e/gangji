package com.strengthvela.training;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.Collections;
import java.util.List;

public final class MainActivity extends Activity {
    private static final int NEARBY = 10;
    private static final int NOTIFICATIONS = 11;
    private static final int EXPORT_LOG = 12;
    private static final int IMPORT_MEDIA = 13;
    private static final String HOME = "file:///android_asset/phone.html";
    private Training training;
    private PersonalData personal;
    private JSONObject app;
    private ExerciseMedia exerciseMedia;
    private List<String> mediaFiles = Collections.emptyList();
    private String islandStatus = "";
    private FrameLayout safeArea;
    private WebView web;
    private boolean ready;
    private boolean connectionPermission;
    private String lastFrame = "";
    private final Runnable observer = this::sendState;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        training = Training.get(this);
        personal = new PersonalData(this);
        app = appInfo();
        exerciseMedia = new ExerciseMedia(this);
        mediaFiles = exerciseMedia.files();
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setAllowContentAccess(false);
        web.getSettings().setAllowFileAccess(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) { return true; }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return exerciseMedia.response(request.getUrl());
            }
        });
        web.addJavascriptInterface(new Phone(), "Strength");
        safeArea = new FrameLayout(this);
        safeArea.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            safeArea.setOnApplyWindowInsetsListener((view, insets) -> {
                var bars = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                int keyboard = insets.getInsets(WindowInsets.Type.ime()).bottom;
                view.setPadding(bars.left, bars.top, bars.right, Math.max(bars.bottom, keyboard));
                return WindowInsets.CONSUMED;
            });
        }
        setContentView(safeArea);
        applyNativeTheme(personal.theme());
        safeArea.requestApplyInsets();
        web.loadUrl(HOME);
    }

    @Override public void onStart() {
        super.onStart();
        training.observer = observer;
        training.updateLink();
        changeService(false);
        sendState();
    }

    @Override public void onStop() {
        if (training.observer == observer) training.observer = null;
        training.updateLink();
        super.onStop();
    }

    @Override protected void onResume() {
        super.onResume();
        training.refreshRestNotification();
        updateIslandStatus();
    }

    private void updateIslandStatus() {
        islandStatus = RestLiveUpdate.status(this);
        sendState();
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        openWorkoutFromNotification();
    }

    @Override public void onDestroy() {
        web.destroy();
        super.onDestroy();
    }

    @SuppressWarnings("deprecation")
    @Override public void onBackPressed() {
        if (ready) web.evaluateJavascript("window.strengthBack()", result -> {
            if ("false".equals(result)) finish();
        });
        else super.onBackPressed();
    }

    private void sendState() {
        if (!ready || isFinishing() || isDestroyed()) return;
        JSONArray history = new JSONArray();
        for (Workout record : training.store.history()) history.put(record.json());
        String status = training.link.watchResponding() && training.confirmedRevision == training.state.rev
                ? "手表已同步" : training.link.status();
        JSONObject frame = Wire.object("workout", training.state.json(), "templates", training.store.templates(),
                "history", history, "status", status, "online", training.link.watchResponding(),
                "hasNode", training.link.hasNode(), "logs", new JSONArray(training.logs), "personal", personal.snapshot(),
                "exerciseMedia", new JSONArray(mediaFiles), "islandStatus", islandStatus, "app", app);
        String json = frame.toString();
        if (json.equals(lastFrame)) return;
        lastFrame = json;
        web.evaluateJavascript("window.strengthUpdate(JSON.parse(" + JSONObject.quote(json) + "))", null);
    }

    private JSONObject appInfo() {
        String version = "";
        long code = 0;
        try {
            var info = getPackageManager().getPackageInfo(getPackageName(), 0);
            version = info.versionName;
            code = Build.VERSION.SDK_INT >= Build.VERSION_CODES.P ? info.getLongVersionCode() : info.versionCode;
        } catch (PackageManager.NameNotFoundException ignored) {
            // our own package is always installed
        }
        return Wire.object("version", version, "code", code, "package", getPackageName(),
                "android", Build.VERSION.RELEASE, "sdk", Build.VERSION.SDK_INT);
    }

    private final class Phone {
        @JavascriptInterface public void ready() {
            runOnUiThread(() -> {
                ready = true;
                lastFrame = "";
                sendState();
                openWorkoutFromNotification();
            });
        }
        @JavascriptInterface public void send(String raw) {
            if (raw.length() > 70_000) return;
            runOnUiThread(() -> {
                if (isDestroyed()) return;
                try { action(new JSONObject(raw)); }
                catch (RuntimeException | JSONException error) {
                    training.log("手机操作错误 · " + error.getClass().getSimpleName()
                            + (error.getMessage() == null ? "" : " · " + error.getMessage()));
                    toast("操作失败，请检查输入或查看日志");
                }
            });
        }
    }

    private void openWorkoutFromNotification() {
        if (!ready || !getIntent().getBooleanExtra(RestNotification.OPEN_WORKOUT, false)) return;
        getIntent().removeExtra(RestNotification.OPEN_WORKOUT);
        web.evaluateJavascript("window.strengthShowWorkout()", null);
    }

    private void action(JSONObject command) throws JSONException {
        switch (command.getString("action")) {
            case "start" -> { training.start(template(command.getJSONObject("template"), true)); changeService(true); }
            case "finish" -> { if (current(command)) training.end(true, command.optBoolean("update")); }
            case "discard" -> { if (current(command)) training.end(false, false); }
            case "deleteHistory" -> {
                if (training.store.deleteHistory(command.getString("session"))) toast("训练记录已删除");
                sendState();
            }
            case "saveTemplate" -> { training.store.saveTemplate(template(command.getJSONObject("template"), false)); sendState(); }
            case "deleteTemplate" -> { training.store.deleteTemplate(command.optLong("id")); sendState(); }
            case "openWatch" -> training.link.openWatch();
            case "reconnect" -> connectWatch();
            case "authorize" -> {
                if (!nearby()) requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT}, NEARBY);
                else training.link.requestPermission();
            }
            case "companion" -> {
                Intent intent = getPackageManager().getLaunchIntentForPackage("com.mi.health");
                if (intent == null) intent = getPackageManager().getLaunchIntentForPackage("com.xiaomi.wearable");
                if (intent != null) startActivity(intent);
                else Toast.makeText(this, "请打开小米运动健康确认手表在线", Toast.LENGTH_LONG).show();
            }
            case "saveProfile" -> { personal.saveProfile(command); sendState(); toast("个人信息已保存"); }
            case "editMeasurement" -> {
                personal.editMeasurement(command.getString("day"), command.getJSONObject("values"));
                sendState();
                toast("身体记录已更新");
            }
            case "deleteMeasurement" -> { personal.deleteMeasurement(command.getString("day")); sendState(); toast("身体记录已删除"); }
            case "saveBodyFields" -> { personal.saveFields(command.getJSONArray("fields")); sendState(); toast("记录项已更新"); }
            case "saveSettings" -> { personal.saveRest(command.getInt("seconds")); sendState(); toast("设置已保存"); }
            case "saveTheme" -> {
                String themeId = command.getString("theme");
                personal.saveTheme(themeId);
                applyNativeTheme(themeId);
                training.onThemeChanged();
                sendState();
                toast("主题已切换");
            }
            case "exportLogs" -> exportLog();
            case "liveUpdateSettings" -> {
                try {
                    startActivity(RestLiveUpdate.settings(this));
                } catch (ActivityNotFoundException missing) {
                    toast("请在系统设置 → 通知中打开杠迹的实时动态");
                }
            }
            case "importExerciseMedia" -> selectExerciseMedia();
            case "uiError" -> training.log("手机界面错误 · " + command.optString("message"));
            case "edit" -> training.editSet(command.getString("session"), command.optInt("id"),
                    command.getString("op"), command.optInt("expected"), command.getInt("value"), command.optLong("token"));
            case "setRest", "addSet", "removeSet", "removeMove", "select" -> training.structure(command);
            case "addMove", "replace" -> {
                validateMove(command);
                if (command.optInt("weight", -1) < 0 || command.optInt("weight") > 5000
                        || command.optInt("reps", -1) < 0 || command.optInt("reps") > 999) throw new IllegalArgumentException();
                training.structure(command);
            }
            case "source" -> {
                Uri url = Uri.parse(command.getString("url"));
                if ("https".equals(url.getScheme()) && ("commons.wikimedia.org".equals(url.getHost())
                        || "creativecommons.org".equals(url.getHost()) || "github.com".equals(url.getHost()))) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, url)); }
                    catch (ActivityNotFoundException ignored) {
                        Toast.makeText(this,"未找到可打开来源链接的浏览器",Toast.LENGTH_SHORT).show();
                    }
                }
            }
            default -> throw new IllegalArgumentException();
        }
    }

    private boolean current(JSONObject command) { return training.state.session.equals(command.optString("session")); }

    private static void validateMove(JSONObject entry) throws JSONException {
        if (!entry.getString("key").matches("[a-z][a-z0-9_-]{0,23}") || entry.getString("name").trim().isEmpty()
                || entry.getString("name").length() > 64) throw new IllegalArgumentException();
    }
    private static JSONObject template(JSONObject input, boolean canBeEmpty) throws JSONException {
        String name = input.getString("name").trim();
        int seconds = input.getInt("restSeconds");
        JSONArray groups = input.getJSONArray("moves"), result = new JSONArray();
        if (name.isEmpty() || name.length() > 30 || seconds < 0 || seconds > 900
                || groups.length() > Workout.MAX_MOVES || (!canBeEmpty && groups.length() == 0)) throw new IllegalArgumentException();
        for (int i = 0; i < groups.length(); i++) {
            JSONObject entry = groups.getJSONObject(i);
            validateMove(entry);
            JSONArray sets = entry.getJSONArray("sets"), rows = new JSONArray();
            if (sets.length() < 1 || sets.length() > Workout.MAX_SETS) throw new IllegalArgumentException();
            for (int j = 0; j < sets.length(); j++) {
                JSONArray row = sets.getJSONArray(j);
                int weight = row.getInt(1), reps = row.getInt(2);
                if (weight < 0 || weight > 5000 || reps < 0 || reps > 999) throw new IllegalArgumentException();
                rows.put(Workout.set(0, weight, reps, 0));
            }
            result.put(Workout.exercise(entry.getString("key"), entry.getString("name"), rows));
        }
        return Wire.object("id", input.optLong("id"), "name", name, "restSeconds", seconds, "moves", result);
    }

    private boolean nearby() {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.S || checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT)
                == PackageManager.PERMISSION_GRANTED;
    }
    private void changeService(boolean ask) {
        Intent intent = new Intent(this, TrainingService.class);
        if (!training.state.active()) return;
        if (!nearby()) {
            if (ask) requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT}, NEARBY);
            return;
        }
        if (!training.serviceRunning) startForegroundService(intent);
        if (ask) requestNotificationPermission();
    }

    private void requestNotificationPermission() {
        if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)
                != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, NOTIFICATIONS);
        }
    }

    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        if (code == NOTIFICATIONS) {
            training.refreshRestNotification();
            updateIslandStatus();
            return;
        }
        if (code != NEARBY) return;
        boolean manual = connectionPermission;
        connectionPermission = false;
        if (nearby()) {
            if (manual) connectWatch();
            changeService(true);
        } else if (manual) {
            training.log("手表连接失败 · 未授予附近设备权限");
            toast("手表连接失败");
        } else if (training.state.active()) {
            requestNotificationPermission();
        }
    }

    private void connectWatch() {
        if (!nearby()) {
            if (!connectionPermission) {
                connectionPermission = true;
                requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT}, NEARBY);
            }
            return;
        }
        training.reconnect(ok -> { if (!isDestroyed()) toast(ok ? "手表连接成功" : "手表连接失败"); });
    }

    @SuppressWarnings("deprecation")
    private void applyNativeTheme(String themeId) {
        AppTheme theme = AppTheme.of(themeId);
        if (safeArea != null) safeArea.setBackgroundColor(theme.bg);
        if (web != null) web.setBackgroundColor(theme.bg);
        getWindow().setStatusBarColor(theme.bg);
        getWindow().setNavigationBarColor(theme.bg);
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController controller = getWindow().getInsetsController();
            if (controller != null) {
                int mask = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS
                        | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                controller.setSystemBarsAppearance(theme.lightBars ? mask : 0, mask);
            }
        } else {
            View decor = getWindow().getDecorView();
            int flags = decor.getSystemUiVisibility();
            if (theme.lightBars) flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            else flags &= ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;
            decor.setSystemUiVisibility(flags);
        }
    }

    private void toast(String message) { Toast.makeText(this, message, Toast.LENGTH_SHORT).show(); }

    @SuppressWarnings("deprecation")
    private void selectExerciseMedia() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType("*/*")
                .putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"application/zip", "application/x-zip-compressed"});
        startActivityForResult(intent, IMPORT_MEDIA);
    }

    private void importExerciseMedia(Uri uri) {
        exerciseMedia.importZip(uri, error -> {
            List<String> files = exerciseMedia.files();
            runOnUiThread(() -> {
                if (isDestroyed()) return;
                mediaFiles = files;
                sendState();
                if (error != null) {
                    training.log("动作动图导入中断 · " + error.getClass().getSimpleName());
                    toast("导入中断 · 本机已保存 " + files.size() + " 张");
                } else {
                    toast("本机已保存 " + files.size() + " 张动图");
                }
            });
        });
    }

    @SuppressWarnings("deprecation")
    private void exportLog() {
        String stamp = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"));
        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType("text/plain").putExtra(Intent.EXTRA_TITLE, "杠迹-日志-" + stamp + ".txt");
        startActivityForResult(intent, EXPORT_LOG);
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (result != RESULT_OK || data == null || data.getData() == null) return;
        Uri destination = data.getData();
        if (request == IMPORT_MEDIA) {
            toast("正在读取本地动图");
            importExerciseMedia(destination);
            return;
        }
        if (request != EXPORT_LOG) return;
        String log = "杠迹诊断日志\n当前手表状态：" + training.link.status() + "\n\n" +
                String.join("\n", training.logs) + "\n";
        new Thread(() -> {
            try (OutputStream stream = getContentResolver().openOutputStream(destination, "wt")) {
                if (stream == null) throw new IOException("无法打开目标文件");
                stream.write(log.getBytes(StandardCharsets.UTF_8));
                runOnUiThread(() -> toast("日志已导出"));
            } catch (IOException | RuntimeException error) {
                runOnUiThread(() -> {
                    training.log("导出日志失败 · " + error.getClass().getSimpleName());
                    toast("日志导出失败");
                });
            }
        }, "export-diagnostics").start();
    }
}
