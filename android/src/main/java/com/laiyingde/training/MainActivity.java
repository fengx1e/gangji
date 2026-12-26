package com.laiyingde.training;

import android.Manifest;
import android.app.Activity;
import com.laiyingde.testlink.Peer;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipDescription;
import android.content.ClipboardManager;
import android.content.SharedPreferences;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.PowerManager;
import android.provider.MediaStore;
import android.provider.Settings;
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
import java.io.File;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Set;

public final class MainActivity extends Activity {
    private static final int NEARBY = 10;
    private static final int NOTIFICATIONS = 11;
    private static final int EXPORT_LOG = 12;
    private static final int EXPORT_DATA = 14;
    private static final int IMPORT_DATA = 15;
    private static final int SAVE_IMAGE = 16;
    private static final int TAKE_PHOTO = 17;
    private static final int PICK_PHOTOS = 18;
    private static final int MAX_PICKED_PHOTOS = 20;
    private static final int CUSTOM_MEDIA_PICK = 19;
    private static final int CUSTOM_MEDIA_PHOTO = 20;
    private static final int CUSTOM_MEDIA_VIDEO = 21;
    private static final int VIDEO_SECONDS = 30;
    private static final int MAX_IMAGE_CHARS = 24 << 20;
    /** Commands that change the cloud snapshot; each queues an upload when sync is on. */
    private static final Set<String> SYNCED = Set.of("journal", "deleteHistory", "editHistory", "pinNote", "saveTemplate",
            "deleteTemplate", "orderTemplates", "saveProfile", "editMeasurement", "deleteMeasurement", "saveBodyFields", "gptUndo",
            "importPlan", "saveCustomExercise", "deleteCustomExercise", "updatePlanFrom", "saveExercisePref");
    /** Shared plans carry this mark; see share.js. */
    private static final String PLAN_MARK = "LAIYINGDE-PLAN-";
    private static final int MAX_CLIP_CHARS = 60_000;
    private byte[] pendingImage;
    private static final String HOME = "file:///android_asset/phone.html";
    private Training training;
    private PersonalData personal;
    private final java.util.concurrent.ExecutorService healthReads = java.util.concurrent.Executors.newSingleThreadExecutor();
    private volatile int healthGeneration;
    private JSONObject recovery;
    private JSONObject app;
    private AppUpdates updates;
    private ProgressPhotos photos;
    private JSONArray photoList = new JSONArray();
    private CustomMedia customMedia;
    private JSONObject customMediaList = new JSONObject();
    /** The custom exercise whose picture or clip is being converted and saved, or "". */
    private String customMediaBusy = "";
    private String islandStatus = "";
    private String backgroundStatus = "";
    private FrameLayout safeArea;
    private WebView web;
    private boolean ready;
    private boolean connectionPermission;
    private final PhoneFrames frames = new PhoneFrames();
    private final Training.Observer observer = this::sendState;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        training = Training.get(this);
        personal = new PersonalData(this);
        app = Backup.appInfo(this);
        Wire.put(app, "updateChannel", AppUpdates.CHANNEL);
        updates = new AppUpdates(this, app.optString("version"), () -> training.state.active(), stateJson -> {
            if (ready && !isDestroyed() && !isFinishing())
                web.evaluateJavascript("window.strengthUpdateStatus(" + stateJson + ")", null);
        });
        LegacyExerciseCleanup.start(getApplicationContext());
        Reminders.schedule(this);
        photos = new ProgressPhotos(this);
        photoList = photos.list();
        customMedia = new CustomMedia(this);
        customMediaList = customMedia.list();
        upgradeCustomMedia();
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setAllowContentAccess(false);
        web.getSettings().setAllowFileAccess(false);
        // Exercise clips are muted loops on our own page: let them start without a tap.
        web.getSettings().setMediaPlaybackRequiresUserGesture(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) { return true; }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                WebResourceResponse photo = photos.response(request.getUrl());
                if (photo != null) return photo;
                WebResourceResponse custom = customMedia.response(request.getUrl(), request.getRequestHeaders());
                if (custom != null) return custom;
                return new WebResourceResponse("text/plain", "UTF-8", 404, "Not Found", Collections.emptyMap(),
                        new java.io.ByteArrayInputStream(new byte[0]));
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
        CloudSync.resume(this);
    }

    @Override public void onStart() {
        super.onStart();
        training.observer = observer;
        training.updateLink();
        training.visibility(true);
        changeService(false);
        sendState();
        CloudSync.pullSoon(this);
    }

    @Override public void onStop() {
        if (training.observer == observer) training.observer = null;
        training.updateLink();
        if (!isChangingConfigurations()) training.visibility(false);
        updates.stop();
        super.onStop();
    }

    @Override protected void onResume() {
        super.onResume();
        if (ready) updates.resume();
        training.refreshNotification();
        updateIslandStatus();
    }

    /** Android lets only the focused app read the clipboard, so a copied plan is looked for here. */
    @Override public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) checkClipboard(false);
    }

    /**
     * Offers to import a plan someone shared as text. Each copied text is read once: the description's timestamp
     * tells a new copy apart without reading the text, and the plan's hash keeps one share from being offered twice.
     */
    private void checkClipboard(boolean asked) {
        if (!ready) return;
        ClipboardManager clipboard = getSystemService(ClipboardManager.class);
        ClipDescription description = clipboard == null ? null : clipboard.getPrimaryClipDescription();
        SharedPreferences seen = getSharedPreferences("clipboard", MODE_PRIVATE);
        if (description == null || !(description.hasMimeType(ClipDescription.MIMETYPE_TEXT_PLAIN)
                || description.hasMimeType(ClipDescription.MIMETYPE_TEXT_HTML))) {
            if (asked) toast("剪贴板里没有来硬的计划");
            return;
        }
        long stamp = description.getTimestamp();
        if (!asked && stamp == seen.getLong("stamp", -1)) return;
        seen.edit().putLong("stamp", stamp).apply();
        ClipData clip = clipboard.getPrimaryClip();
        CharSequence raw = clip == null || clip.getItemCount() == 0 ? null : clip.getItemAt(0).coerceToText(this);
        String text = raw == null ? "" : raw.toString();
        int mark = planAt(text);
        if (text.length() > MAX_CLIP_CHARS || mark < 0) {
            if (asked) toast("剪贴板里没有来硬的计划");
            return;
        }
        int hash = text.substring(mark).trim().hashCode();
        if (!asked && seen.getInt("plan", 0) == hash) return;
        seen.edit().putInt("plan", hash).apply();
        web.evaluateJavascript("window.strengthClipboard(" + JSONObject.quote(text) + "," + asked + ")", null);
    }

    /** Where a plan code starts; -1 when there is none. */
    static int planAt(String text) {
        return text.indexOf(PLAN_MARK);
    }

    private void copyReview(String text) {
        ClipboardManager clipboard = getSystemService(ClipboardManager.class);
        if (clipboard == null || text.trim().isEmpty() || text.length() > 20_000) {
            toast("未能复制，请长按文字手动复制");
            return;
        }
        ClipData clip = ClipData.newPlainText("来硬的训练复盘", text);
        android.os.PersistableBundle extras = new android.os.PersistableBundle();
        extras.putBoolean("android.content.extra.IS_SENSITIVE", true);
        clip.getDescription().setExtras(extras);
        clipboard.setPrimaryClip(clip);
        if (Build.VERSION.SDK_INT < 33) toast("已复制训练提示词");
    }

    /** Sends text to an app the user picks (ChatGPT, Claude, 豆包…), and copies it for apps that open without it. */
    private void shareText(String text, String title) {
        if (text.trim().isEmpty() || text.length() > 20_000) { toast("内容为空或过长"); return; }
        copyReview(text);
        Intent send = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text);
        try { startActivity(Intent.createChooser(send, title.isEmpty() || title.length() > 20 ? "分享" : title)); }
        catch (ActivityNotFoundException none) { toast("没有可用于分享的应用，已复制"); }
    }

    private void copyText(String text) {
        ClipboardManager clipboard = getSystemService(ClipboardManager.class);
        if (clipboard == null || text.isEmpty() || text.length() > MAX_CLIP_CHARS) return;
        clipboard.setPrimaryClip(ClipData.newPlainText("来硬的训练计划", text));
        // Coming back to the app should not offer the user their own plan.
        int at = planAt(text);
        if (at >= 0) getSharedPreferences("clipboard", MODE_PRIVATE).edit()
                .putInt("plan", text.substring(at).trim().hashCode()).apply();
        // Android 13+ confirms copies itself.
        if (Build.VERSION.SDK_INT < 33) toast("已复制，粘贴发给好友即可");
    }

    /** HyperOS freezes background apps under battery optimisation; the watch then looks offline. */
    static String backgroundStatus(android.content.Context context) {
        PowerManager power = context.getSystemService(PowerManager.class);
        if (power == null) return "未知";
        return power.isIgnoringBatteryOptimizations(context.getPackageName()) ? "不受电池优化限制"
                : "受电池优化限制 · 切到其他应用后手表可能离线，建议在应用设置 → 省电策略选「无限制」";
    }

    private void updateIslandStatus() {
        islandStatus = RestLiveUpdate.status(this);
        backgroundStatus = backgroundStatus(this);
        sendState();
    }

    @Override protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        openWorkoutFromNotification();
    }

    private HeartLink heart;

    @Override public void onDestroy() {
        if(heart!=null)heart.close();
        healthReads.shutdownNow();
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

    private void sendState() { sendState(true); }

    private void sendState(boolean full) {
        if (!ready || isFinishing() || isDestroyed()) return;
        if(full) TrainingWidget.update(this,training.store,training.state);
        String status = training.link.watchResponding() && training.confirmedRevision == training.state.rev
                ? "手表已同步" : training.link.status();
        String script = frames.update(full, training.state, status, training.link.watchResponding(),
                training.link.hasNode(), training.logRevision, training.logs, this::pageData);
        if (script != null) web.evaluateJavascript(script, null);
    }

    private JSONObject pageData() {
        JSONArray history = new JSONArray();
        for (Workout record : training.store.history()) history.put(record.json());
        return Wire.object("templates", training.store.templates(), "history", history, "personal", personal.snapshot(),
                "photos", photoList, "customMedia", customMediaList, "customMediaBusy", customMediaBusy,
                "debug", (getApplicationInfo().flags & android.content.pm.ApplicationInfo.FLAG_DEBUGGABLE) != 0, "islandStatus", islandStatus, "backgroundStatus", backgroundStatus, "app", app,
                "cloudSync", new CloudSync(this).snapshot(), "gptChanges", new GptChanges(this).snapshot(),
                "watchFinished", training.watchFinished(), "night", Training.night(this));
    }

    private final class Phone {
        /** Read once per WebView. Keep the catalog out of training frames and user backups. */
        @JavascriptInterface public String motions() {
            try {
                byte[] index = RemoteIO.read(getAssets().open("motions/index.json"), 256 * 1024);
                return new JSONArray(new String(index, StandardCharsets.UTF_8)).toString();
            } catch (java.io.IOException | JSONException ignored) {
                return "[]";
            }
        }
        /** Optional local media variants for plate-loaded and selectorized stations. */
        @JavascriptInterface public String motionVariants() {
            try {
                byte[] data = RemoteIO.read(getAssets().open("motions/variants.json"), 64 * 1024);
                return new JSONObject(new String(data, StandardCharsets.UTF_8)).toString();
            } catch (java.io.IOException | JSONException ignored) {
                return "{}";
            }
        }
        @JavascriptInterface public void ready() {
            runOnUiThread(() -> {
                ready = true;
                sendState();
                openWorkoutFromNotification();
                updates.resume();
                if (hasWindowFocus()) checkClipboard(false);
            });
        }
        /** A PNG data URL drawn by the page: "share" opens the system share sheet, "save" stores it in Pictures. */
        @JavascriptInterface public void image(String dataUrl, String mode) {
            if (dataUrl == null || dataUrl.length() > MAX_IMAGE_CHARS || !dataUrl.startsWith("data:image/png;base64,")) return;
            new Thread(() -> {
                byte[] png;
                try { png = android.util.Base64.decode(dataUrl.substring(dataUrl.indexOf(',') + 1), android.util.Base64.DEFAULT); }
                catch (IllegalArgumentException invalid) { return; }
                runOnUiThread(() -> {
                    if (isDestroyed()) return;
                    if ("save".equals(mode)) saveImage(png);
                    else shareImage(png);
                });
            }, "decode-image").start();
        }
        @JavascriptInterface public void csv(String text) {
            if(text==null||text.length()>Backup.MAX_BYTES)return;
            runOnUiThread(()->{
                if(isDestroyed())return;
                pendingCsv=text;
                createDocument("text/csv","LaiYingDe-"+stamp()+".csv",WRITE_CSV);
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
                    // Validation messages are written for the user; anything else points to the log.
                    boolean shown = error instanceof IllegalArgumentException && error.getMessage() != null
                            && !(error instanceof NumberFormatException);
                    toast(shown ? error.getMessage() : "操作失败，请检查输入或查看日志");
                }
            });
        }
    }

    private void openWorkoutFromNotification() {
        long plan = ready ? getIntent().getLongExtra(PlanWidget.START_PLAN, 0) : 0;
        if (plan > 0) {
            // From the plan widget or a training-day reminder: the page starts it, with its checks and this week.
            getIntent().removeExtra(PlanWidget.START_PLAN);
            web.evaluateJavascript("window.strengthStartPlan&&window.strengthStartPlan(" + plan + ")", null);
            return;
        }
        if (!ready || !getIntent().getBooleanExtra(WorkoutNotification.OPEN_WORKOUT, false)) return;
        getIntent().removeExtra(WorkoutNotification.OPEN_WORKOUT);
        web.evaluateJavascript("window.strengthShowWorkout()", null);
    }

    private void action(JSONObject command) throws JSONException {
        String type = command.getString("action");
        switch (type) {
            case "appUpdate" -> updates.command(command.optString("op"));
            case "start" -> { training.start(Templates.parse(command.getJSONObject("template"), true)); changeService(true); }
            case "finish" -> { if (current(command)) training.end(true, command.optBoolean("update")); }
            case "discard" -> { if (current(command)) training.end(false, false); }
            case "watchFinishedSeen" -> { training.watchFinishedSeen(command.optString("session")); sendState(); }
            case "updatePlanFrom" -> {
                // Same plan update as "finish" with update=true, for a workout the watch already saved.
                Workout record = training.store.historyEntry(command.getString("session"));
                if (record == null) throw new IllegalArgumentException("找不到这条训练记录");
                if (record.templateId <= 0) throw new IllegalArgumentException("这次训练不是从计划开始的");
                training.store.saveTemplate(record.template());
                toast("计划已更新");
                sendState();
            }
            case "deleteHistory" -> {
                if (training.store.deleteHistory(command.getString("session"))) toast("训练记录已删除");
                sendState();
            }
            case "health" -> {
                if (Build.VERSION.SDK_INT<34){toast("此设备请继续使用本地记录");return;}
                Workout record=command.has("session")?training.store.historyEntry(command.getString("session")):null;
                if(record==null&&command.has("session")){toast("找不到训练");return;}
                try{HealthLink.execute(this,record,this::toast,this::sendState);}
                catch(RuntimeException|LinkageError unavailable){toast("此设备暂不可用，请检查系统健康服务");}
            }
            case "heart" -> {
                if(heart==null)heart=new HeartLink(this,value->web.evaluateJavascript("window.strengthPulse("+JSONObject.quote(value)+")",null));
                try {
                    if(command.optBoolean("stop"))heart.close();else heart.choose();
                } catch (RuntimeException unavailable) {
                    heart.close();
                    toast("请检查蓝牙连接和授权");
                }
            }
            case "readCsv" -> startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                    .setType("*/*").addCategory(Intent.CATEGORY_OPENABLE),READ_CSV);
            case "remote" -> RemoteCommands.perform(this,command,this::reply);
            case "davStatus" -> reply("status",DavJob.status(this));
            case "journal" -> { training.store.journal(command.getJSONArray("changes")); sendState(); }
            case "preference" -> {
                personal.preference(command);
                if ("reminder".equals(command.optString("key"))) {
                    Reminders.schedule(this);
                    if (command.optJSONObject("value") != null) requestNotificationPermission();
                }
                if ("lang".equals(command.optString("key"))) { Lang.reset(); TrainingWidget.update(this, training.store, training.state); }
                sendState();
            }
            case "editHistory" -> {
                Workout record = training.store.historyEntry(command.getString("session"));
                if (record == null) throw new IllegalArgumentException("找不到这条训练记录");
                JSONArray moves = command.getJSONArray("moves");
                for (int i = 0; i < moves.length(); i++) Templates.validateMove(moves.getJSONObject(i));
                JSONObject marks = command.optJSONObject("marks"), notes = command.optJSONObject("notes");
                record.editFinished(moves, marks == null ? new JSONObject() : marks, notes == null ? new JSONObject() : notes);
                if (training.store.replaceHistory(record)) toast("训练记录已更新");
                sendState();
            }
            case "pinNote" -> { personal.pinNote(command.getString("key"), command.optString("text")); sendState(); }
            case "saveGyms" -> { personal.saveGyms(command.getJSONObject("gyms")); sendState(); }
            case "setBodySex" -> { personal.saveBodySex(command.getString("sex")); sendState(); }
            case "healthRead" -> readHealth(command);
            case "healthWeight" -> {
                String today = HealthHub.today().toString();
                if (recovery != null && new CloudSync(this).enabled() && today.equals(recovery.optString("day"))
                        && recovery.optDouble("kg", 0) > 0 && personal.importWeight(today, recovery.optDouble("kg"))) {
                    CloudSync.changed(this);
                    sendState();
                    toast("已导入今日体重");
                }
            }
            case "cloudSyncSave" -> { if (!saveCloudSync(command)) return; }
            case "cloudSyncNow" -> {
                CloudSync sync = new CloudSync(this);
                if (!sync.enabled()) { toast("请先开启同步"); return; }
                sync.markDirty(System.currentTimeMillis());
                CloudSync.schedule(this, 0);
                sendState();
                toast("已开始同步，联网后完成");
            }
            case "cloudSyncTest" -> testCloudSync();
            case "gptUndo" -> {
                try {
                    String summary = new GptChanges(this).undo(GptChanges.local(training.store, personal, this),
                            command.getString("id"), System.currentTimeMillis());
                    toast("已撤销：" + summary);
                } catch (IllegalArgumentException refused) {
                    toast(refused.getMessage() == null ? "无法撤销" : refused.getMessage());
                    sendState();
                    return;
                }
                sendState();
            }
            case "cloudSyncClear" -> { new CloudSync(this).clear(this); resetHealth(); sendState(); toast("已关闭同步并清除本机凭证"); }
            case "exportData" -> createDocument("application/json", "来硬的-备份-" + stamp() + ".json", EXPORT_DATA);
            case "importData" -> selectBackup();
            case "saveTemplate" -> { training.store.saveTemplate(Templates.parse(command.getJSONObject("template"), false)); sendState(); }
            case "deleteTemplate" -> { training.store.deleteTemplate(command.optLong("id")); sendState(); }
            case "orderTemplates" -> {
                JSONArray ids = command.getJSONArray("ids");
                List<Long> order = new ArrayList<>();
                for (int i = 0; i < ids.length() && i < 200; i++) order.add(ids.getLong(i));
                training.store.orderTemplates(order);
                sendState();
            }
            case "copyReview" -> copyReview(command.getString("text"));
            case "copyText" -> copyText(command.optString("text"));
            case "shareText" -> shareText(command.optString("text"), command.optString("title", "分享"));
            case "readClipboard" -> checkClipboard(true);
            case "importPlan" -> {
                JSONObject plan = Templates.parse(command.getJSONObject("template"), false);
                JSONArray custom = command.optJSONArray("custom");
                if (custom != null) personal.addCustomExercises(custom);
                plan.remove("position");
                training.store.saveTemplate(plan.put("id", 0));
                sendState();
                toast("已导入计划「" + plan.getString("name") + "」");
            }
            case "saveCustomExercise" -> {
                JSONObject exercise = command.getJSONObject("exercise");
                personal.saveCustomExercise(exercise);
                // A renamed exercise takes its new name in the plans too; past workouts keep the name they had.
                training.store.renameInTemplates(exercise.getString("k"), exercise.getString("n").trim());
                sendState();
            }
            case "deleteCustomExercise" -> {
                String key = command.getString("key");
                personal.deleteCustomExercise(key);
                customMedia.remove(key);
                customMediaList = customMedia.list();
                sendState();
                toast("自定义动作已删除");
            }
            case "customMediaPick" -> customMediaPick(command.optString("key"));
            case "customMediaPhoto" -> customMediaCapture(command.optString("key"), false);
            case "customMediaVideo" -> customMediaCapture(command.optString("key"), true);
            case "customMediaRemove" -> {
                customMedia.remove(command.optString("key"));
                customMediaList = customMedia.list();
                sendState();
                toast("已移除");
            }
            case "openWatch" -> training.link.openWatch();
            case "reconnect" -> connectWatch();
            case "authorize" -> {
                if (!nearby()) requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT}, NEARBY);
                else training.link.requestPermission();
            }
            case "androidWatch" -> new android.app.AlertDialog.Builder(this)
                .setTitle("连接安卓表 · 实验功能")
                .setMessage("将暂停小米手表联动。选中的已配对设备可查看和编辑当前训练，包括结束训练。仅使用可信设备和模拟数据。请先在手表点「连接手机」。")
                .setPositiveButton("选已配对的表", (dialog, which) -> pickAndroidWatch())
                .setNegativeButton("取消", null).show();
            case "xiaomiWatch" -> {
                if (training.link.androidMode()) training.selectWatch(null);
                toast("已使用小米手表连接");
                sendState();
            }
            case "companion" -> {
                Intent intent = getPackageManager().getLaunchIntentForPackage("com.mi.health");
                if (intent == null) intent = getPackageManager().getLaunchIntentForPackage("com.xiaomi.wearable");
                if (intent != null) startActivity(intent);
                else Toast.makeText(this, Lang.of(this).t("请打开小米运动健康确认手表在线"), Toast.LENGTH_LONG).show();
            }
            case "saveProfile" -> { personal.saveProfile(command); sendState(); toast("个人信息已保存"); }
            case "editMeasurement" -> {
                personal.editMeasurement(command.getString("day"), command.getJSONObject("values"));
                sendState();
                toast("身体记录已更新");
            }
            case "deleteMeasurement" -> { personal.deleteMeasurement(command.getString("day")); sendState(); toast("身体记录已删除"); }
            case "saveBodyFields" -> { personal.saveFields(command.getJSONArray("fields")); sendState(); toast("记录项已更新"); }
            case "saveExercisePref" -> {
                personal.saveExercisePref(command.getString("key"), command.optJSONObject("pref"));
                sendState();
            }
            case "saveSettings" -> { personal.saveRest(command.getInt("seconds")); sendState(); toast("设置已保存"); }
            case "saveBanter" -> {
                personal.saveBanter(command.getBoolean("enabled"));
                training.publish(null);
                sendState();
            }
            case "saveTheme" -> {
                String themeId = command.getString("theme");
                personal.saveTheme(themeId);
                applyNativeTheme(themeId);
                training.onThemeChanged();
                sendState();
                toast("外观已切换");
            }
            case "exportLogs" -> exportLog();
            case "liveUpdateSettings" -> {
                try {
                    startActivity(RestLiveUpdate.settings(this));
                } catch (ActivityNotFoundException missing) {
                    toast("请在系统设置 → 通知中打开来硬的的实时动态");
                }
            }
            case "appSettings" -> {
                try {
                    startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                            Uri.fromParts("package", getPackageName(), null)));
                } catch (ActivityNotFoundException missing) {
                    toast("请在系统设置 → 应用管理中找到来硬的");
                }
            }
            case "takePhoto" -> takePhoto();
            case "pickPhotos" -> pickPhotos();
            case "deletePhoto" -> {
                if (photos.delete(command.optString("id"))) {
                    photoList = photos.list();
                    sendState();
                    toast("照片已删除");
                }
            }
            case "uiError" -> training.log("手机界面错误 · " + command.optString("message"));
            case "edit" -> training.editSet(command.getString("session"), command.optInt("id"),
                    command.getString("op"), command.optInt("expected"), command.getInt("value"), command.optLong("token"));
            case "sessionTool" -> training.structure(command);
            case "pause" -> training.structure(command);
            case "undoLive" -> training.undo(command);
            case "setRest", "addSet", "addWarmup", "removeSet", "removeMove", "select", "markSet", "moveNote", "setMoveMeta", "splitSides" -> training.structure(command);
            case "addMove", "replace" -> {
                Templates.validateMove(command);
                int maxSecond = Workout.maxCol2(Workout.logOf(command));
                int dist = command.optInt("distance", 0);
                if (command.optInt("weight", -1) < 0 || command.optInt("weight") > Workout.MAX_WEIGHT
                        || command.optInt("reps", -1) < 0 || command.optInt("reps") > maxSecond
                        || dist < 0 || dist > Workout.MAX_DISTANCE) throw new IllegalArgumentException();
                training.structure(command);
            }
            case "source" -> {
                Uri url = Uri.parse(command.getString("url"));
                if ("https".equals(url.getScheme()) && ("commons.wikimedia.org".equals(url.getHost())
                        || "creativecommons.org".equals(url.getHost()) || "github.com".equals(url.getHost())
                        || url.toString().startsWith("https://r0cha4lx2kh.feishu.cn/share/base/shrcnGQEtd4j6pwlEV16r98sBzc?prefill_"))) {
                    try { startActivity(new Intent(Intent.ACTION_VIEW, url)); }
                    catch (ActivityNotFoundException ignored) {
                        Toast.makeText(this,Lang.of(this).t("未找到可打开来源链接的浏览器"),Toast.LENGTH_SHORT).show();
                    }
                }
            }
            default -> throw new IllegalArgumentException();
        }
        boolean setting = "saveGyms".equals(type) || ("preference".equals(type)
                && CloudTraining.shared(command.optString("key")));
        if (SYNCED.contains(type) || (setting && new CloudSync(this).shareTraining())) CloudSync.changed(this);
    }

    private void resetHealth() {
        healthGeneration++;
        recovery = null;
        web.evaluateJavascript("window.LaiyingdeHealth?.reset()", null);
    }

    private void readHealth(JSONObject command) throws JSONException {
        CloudSync sync = new CloudSync(this);
        if (!sync.enabled() || !sync.hasToken() || !sync.hasKey()) return;
        String session = command.optString("session");
        Workout record = session.isEmpty() ? null : training.store.historyEntry(session);
        if (!session.isEmpty() && record == null) return;
        HealthHub.Query query = record == null ? HealthHub.recovery(HealthHub.today())
                : HealthHub.workout(record.startedAt, record.endedAt);
        int generation = healthGeneration, id = command.optInt("requestId");
        String base = sync.base();
        healthReads.execute(() -> {
            if (generation != healthGeneration) return;
            JSONObject response;
            try { response = sync.health(query, base); }
            catch (GeneralSecurityException | RuntimeException unavailable) { response = null; }
            JSONObject data = query.extract(response);
            runOnUiThread(() -> {
                if (isDestroyed() || isFinishing() || generation != healthGeneration || !sync.enabled()) return;
                if (session.isEmpty()) recovery = data;
                web.evaluateJavascript("window.LaiyingdeHealth?.receive(" + id + "," + data + ")", null);
            });
        });
    }

    private boolean saveCloudSync(JSONObject command) {
        CloudSync sync = new CloudSync(this);
        try {
            sync.configure(command.optString("url"), command.optString("key"), command.optString("token"), command.optBoolean("enabled"),
                    command.optBoolean("shareTraining"));
        } catch (IllegalArgumentException invalid) {
            toast(invalid.getMessage());
            return false;
        } catch (GeneralSecurityException failed) {
            training.log("同步设置保存失败 · " + failed.getClass().getSimpleName());
            toast("无法安全保存凭证");
            return false;
        }
        resetHealth();
        if (sync.enabled()) {
            sync.markDirty(System.currentTimeMillis());
            CloudSync.schedule(this, 0);
            toast("已保存，正在同步");
        } else {
            CloudSync.cancel(this);
            toast("已保存，自动同步已关闭");
        }
        sendState();
        return true;
    }

    private void testCloudSync() {
        CloudSync sync = new CloudSync(this);
        if (sync.base().isEmpty() || !sync.hasKey() || !sync.hasToken()) { toast("请先填写服务器地址、网关令牌和上传密钥"); return; }
        CloudSync.Credentials auth;
        try { auth = sync.credentials(); }
        catch (GeneralSecurityException | RuntimeException unreadable) { toast("无法读取网关令牌或上传密钥，请重新填写"); return; }
        toast("正在测试连接");
        new Thread(() -> {
            CloudSync.Result result = sync.status(auth);
            runOnUiThread(() -> {
                training.log("测试同步连接 · " + (result.code() == 0 ? "无响应" : "HTTP " + result.code()));
                if (isDestroyed()) return;
                if (result.outcome() == CloudSync.Outcome.OK) {
                    toast(result.body().optLong("exportedAt") <= 0 ? "连接成功，服务器上还没有数据"
                            : "连接成功，服务器上有 " + result.body().optInt("workouts") + " 次训练，数据截至 "
                            + DateTimeFormatter.ofPattern("M月d日 HH:mm").format(java.time.Instant.ofEpochMilli(
                                    result.body().optLong("exportedAt")).atZone(java.time.ZoneId.systemDefault())));
                } else {
                    toast(result.message());
                }
            });
        }, "cloud-sync-test").start();
    }

    private boolean current(JSONObject command) { return training.state.session.equals(command.optString("session")); }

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
        if(code==811||code==812){
            toast(results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED?"授权完成，请再次点按操作":"未授权，仍可离线训练");
            return;
        }
        if (code == NOTIFICATIONS) {
            training.refreshNotification();
            updateIslandStatus();
            return;
        }
        if (code == Peer.REQUEST_CONNECT) {
            if (nearby()) pickAndroidWatch();
            else toast("未获得蓝牙权限，原连接保持不变");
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

    private void pickAndroidWatch() {
        Peer.choose(this, device -> {
            training.selectWatch(device);
            toast("正在等待安卓表回执");
            sendState();
        }, () -> {});
    }

    private void connectWatch() {
        if (!nearby()) {
            if (!connectionPermission) {
                connectionPermission = true;
                requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT}, NEARBY);
            }
            return;
        }
        training.reconnect(ok -> {
            if (isDestroyed() || isFinishing()) return;
            if (!ok && training.link.hasSilentListener()) explainSilentWatch();
            else toast(ok ? "手表连接成功" : "手表连接失败");
        });
    }

    /** Sending works but nothing comes back. Only the user can restart 小米运动健康, so say how. */
    private void explainSilentWatch() {
        Lang lang = Lang.of(this);
        new android.app.AlertDialog.Builder(this)
                .setTitle(lang.t("没有收到手表的消息"))
                .setMessage(lang.t("请先确认手表上已打开来硬的，再试一次。") + "\n\n"
                        + lang.t("仍连不上时，在小米运动健康的应用信息里点「强行停止」，再打开它，等手表连上后重试。") + "\n\n"
                        + lang.t("手表上还没同步的组会保留，连上后自动补进记录。连上之前，请不要放弃本次训练。"))
                .setPositiveButton(lang.t("打开应用信息"), (dialog, which) -> companionSettings())
                .setNegativeButton(lang.t("知道了"), null).show();
    }

    private void companionSettings() {
        String name = getPackageManager().getLaunchIntentForPackage("com.mi.health") != null ? "com.mi.health" : "com.xiaomi.wearable";
        try {
            startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS, Uri.fromParts("package", name, null)));
        } catch (ActivityNotFoundException missing) {
            toast("请在系统设置 → 应用管理中找到小米运动健康");
        }
    }

    @SuppressWarnings("deprecation")
    private void applyNativeTheme(String themeId) {
        AppTheme theme = AppTheme.resolve(themeId, Training.night(this));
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

    private void toast(String message) { Toast.makeText(this, Lang.of(this).t(message), Toast.LENGTH_SHORT).show(); }

    /** The system camera writes into CameraProvider's single capture file; the result moves it into the wall. */
    @SuppressWarnings("deprecation")
    private void takePhoto() {
        File capture = CameraProvider.file(this);
        capture.delete();
        Uri target = CameraProvider.uri();
        Intent intent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE)
                .putExtra(MediaStore.EXTRA_OUTPUT, target)
                .addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        intent.setClipData(ClipData.newRawUri("", target));
        try {
            startActivityForResult(intent, TAKE_PHOTO);
        } catch (ActivityNotFoundException | SecurityException missing) {
            toast("没有找到可用的相机应用");
        }
    }

    @SuppressWarnings("deprecation")
    private void pickPhotos() {
        Intent intent;
        if (Build.VERSION.SDK_INT >= 33) {
            intent = new Intent(MediaStore.ACTION_PICK_IMAGES)
                    .putExtra(MediaStore.EXTRA_PICK_IMAGES_MAX, Math.min(MAX_PICKED_PHOTOS, MediaStore.getPickImagesMaxLimit()));
        } else {
            intent = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("image/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
        }
        try {
            startActivityForResult(intent, PICK_PHOTOS);
        } catch (ActivityNotFoundException missing) {
            toast("没有找到可用的相册");
        }
    }

    private void savePhotos(List<ProgressPhotos.Source> sources, List<Uri> uris, long takenAt, Runnable after) {
        toast("正在保存照片…");
        new Thread(() -> {
            int saved = 0, failed = 0;
            List<String> errors = new java.util.ArrayList<>();
            for (int i = 0; i < Math.max(sources.size(), uris.size()); i++) {
                try {
                    if (i < sources.size()) photos.add(sources.get(i), takenAt, System.currentTimeMillis());
                    else photos.addUri(getContentResolver(), uris.get(i));
                    saved++;
                } catch (IOException | RuntimeException | OutOfMemoryError error) {
                    failed++;
                    errors.add("照片保存失败 · " + error.getClass().getSimpleName()
                            + (error.getMessage() == null ? "" : " · " + error.getMessage()));
                }
            }
            if (after != null) after.run();
            JSONArray next = photos.list();
            int ok = saved, bad = failed;
            runOnUiThread(() -> {
                // Logging refreshes the page, which only the main thread may do.
                for (String line : errors) training.log(line);
                if (isDestroyed()) return;
                photoList = next;
                sendState();
                toast(bad == 0 ? "已保存 " + ok + " 张照片" : "已保存 " + ok + " 张，" + bad + " 张失败");
            });
        }, "save-photos").start();
    }

    /** The custom exercise the next gallery or camera result belongs to; kept across a process restart. */
    private void pendingMediaKey(String key) {
        getSharedPreferences("custom-media", MODE_PRIVATE).edit().putString("pending", key).apply();
    }

    private String pendingMediaKey() { return getSharedPreferences("custom-media", MODE_PRIVATE).getString("pending", ""); }

    @SuppressWarnings("deprecation")
    private void customMediaPick(String key) {
        if (!CustomMedia.validKey(key)) return;
        pendingMediaKey(key);
        Intent intent = new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                .putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"image/*", "video/*"});
        try {
            startActivityForResult(intent, CUSTOM_MEDIA_PICK);
        } catch (ActivityNotFoundException missing) {
            toast("没有找到可用的相册");
        }
    }

    @SuppressWarnings("deprecation")
    private void customMediaCapture(String key, boolean video) {
        if (!CustomMedia.validKey(key)) return;
        pendingMediaKey(key);
        String name = video ? CameraProvider.VIDEO : "capture.jpg";
        File capture = CameraProvider.file(this, name);
        capture.delete();
        Uri target = CameraProvider.uri(name);
        Intent intent = new Intent(video ? MediaStore.ACTION_VIDEO_CAPTURE : MediaStore.ACTION_IMAGE_CAPTURE)
                .putExtra(MediaStore.EXTRA_OUTPUT, target)
                .addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION);
        if (video) intent.putExtra(MediaStore.EXTRA_DURATION_LIMIT, VIDEO_SECONDS).putExtra(MediaStore.EXTRA_SIZE_LIMIT, CustomMedia.MAX_VIDEO);
        intent.setClipData(ClipData.newRawUri("", target));
        try {
            startActivityForResult(intent, video ? CUSTOM_MEDIA_VIDEO : CUSTOM_MEDIA_PHOTO);
        } catch (ActivityNotFoundException | SecurityException missing) {
            toast("没有找到可用的相机应用");
        }
    }

    /** Once: demos saved by 0.4.1 become square, converted and get a copy for the lists. */
    private void upgradeCustomMedia() {
        new Thread(() -> {
            int redone = customMedia.upgrade(new File(getFilesDir(), "custom-media-v2.done"));
            if (redone == 0) return;
            JSONObject next = customMedia.list();
            runOnUiThread(() -> {
                training.log("自定义动作演示已更新为正方形 · " + redone + " 个");
                if (isDestroyed()) return;
                customMediaList = next;
                sendState();
            });
        }, "custom-media-upgrade").start();
    }

    private void saveCustomMedia(String key, CustomMedia.Source source, Runnable after) {
        customMediaBusy = key;
        sendState();
        new Thread(() -> {
            String error = null;
            CustomMedia.Saved saved = null;
            try {
                saved = customMedia.save(key, source);
            } catch (IOException | RuntimeException | OutOfMemoryError failed) {
                error = failed.getMessage() == null ? failed.getClass().getSimpleName() : failed.getMessage();
            }
            if (after != null) after.run();
            JSONObject next = customMedia.list();
            String problem = error, unconverted = saved == null ? null : saved.unconverted();
            runOnUiThread(() -> {
                if (problem != null) training.log("自定义动作媒体保存失败 · " + problem);
                if (unconverted != null) training.log("自定义动作媒体未转换，按原文件保存 · " + unconverted);
                if (key.equals(customMediaBusy)) customMediaBusy = "";
                if (isDestroyed()) return;
                customMediaList = next;
                sendState();
                toast(problem != null ? "保存失败：" + problem : unconverted != null ? "已保存（没能转换格式，按原文件保存）" : "已保存");
            });
        }, "save-custom-media").start();
    }

    private static final int WRITE_CSV=4301, READ_CSV=4302;
    private String pendingCsv;
    private void reply(String kind,String text){
        if(isDestroyed())return;
        if(kind.equals("restore")){
            new android.app.AlertDialog.Builder(this).setTitle("恢复 WebDAV 快照")
                .setMessage("只补充本机缺少的数据。确认恢复？").setNegativeButton("取消",null)
                .setPositiveButton("恢复",(dialog,which)->restoreText(text)).show();
            return;
        }
        web.evaluateJavascript("window.strengthRemote("+JSONObject.quote(kind)+","+JSONObject.quote(text)+")",null);
    }

    private void exportLog() { createDocument("text/plain", "来硬的-日志-" + stamp() + ".txt", EXPORT_LOG); }

    private static String stamp() { return LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss")); }

    @SuppressWarnings("deprecation")
    private void createDocument(String type, String title, int request) {
        Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType(type).putExtra(Intent.EXTRA_TITLE, title);
        startActivityForResult(intent, request);
    }

    private void writeDocument(Uri destination, byte[] bytes, String done, String failed, String name) {
        new Thread(() -> {
            try (OutputStream stream = getContentResolver().openOutputStream(destination, "wt")) {
                if (stream == null) throw new IOException("无法打开目标文件");
                stream.write(bytes);
                runOnUiThread(() -> toast(done));
            } catch (IOException | RuntimeException error) {
                runOnUiThread(() -> {
                    training.log(failed + " · " + error.getClass().getSimpleName());
                    toast(failed);
                });
            }
        }, name).start();
    }

    private void exportData(Uri destination) {
        List<Workout> history = training.store.history();
        JSONObject backup = Backup.build(app, training.store.templates(), history, personal.deviceBackup(), System.currentTimeMillis());
        writeDocument(destination, backup.toString().getBytes(StandardCharsets.UTF_8),
                "已导出 " + history.size() + " 次训练", "备份导出失败", "export-backup");
    }

    private static String imageName() { return "laiyingde-" + stamp() + ".png"; }

    private void shareImage(byte[] png) {
        new Thread(() -> {
            try {
                java.io.File folder = new java.io.File(getCacheDir(), ShareProvider.FOLDER);
                if (!folder.isDirectory() && !folder.mkdirs()) throw new IOException("无法创建分享目录");
                java.io.File[] old = folder.listFiles();
                if (old != null) for (java.io.File file : old) if (System.currentTimeMillis() - file.lastModified() > 3_600_000L) file.delete();
                String name = imageName();
                try (OutputStream stream = new java.io.FileOutputStream(new java.io.File(folder, name))) { stream.write(png); }
                runOnUiThread(() -> {
                    Intent send = new Intent(Intent.ACTION_SEND).setType("image/png")
                            .putExtra(Intent.EXTRA_STREAM, ShareProvider.uri(name))
                            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                    send.setClipData(android.content.ClipData.newRawUri("", ShareProvider.uri(name)));
                    try { startActivity(Intent.createChooser(send, "分享训练小结")); }
                    catch (ActivityNotFoundException none) { toast("没有可用于分享的应用"); }
                });
            } catch (IOException | RuntimeException error) {
                runOnUiThread(() -> {
                    training.log("分享图片失败 · " + error.getClass().getSimpleName());
                    toast("分享图片失败");
                });
            }
        }, "share-image").start();
    }

    private void saveImage(byte[] png) {
        if (Build.VERSION.SDK_INT < 29) {
            pendingImage = png;
            createDocument("image/png", imageName(), SAVE_IMAGE);
            return;
        }
        new Thread(() -> {
            android.content.ContentResolver resolver = getContentResolver();
            android.content.ContentValues values = new android.content.ContentValues();
            values.put(android.provider.MediaStore.Images.Media.DISPLAY_NAME, imageName());
            values.put(android.provider.MediaStore.Images.Media.MIME_TYPE, "image/png");
            values.put(android.provider.MediaStore.Images.Media.RELATIVE_PATH, android.os.Environment.DIRECTORY_PICTURES + "/来硬的");
            values.put(android.provider.MediaStore.Images.Media.IS_PENDING, 1);
            Uri item = null;
            try {
                item = resolver.insert(android.provider.MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values);
                if (item == null) throw new IOException("无法创建图片");
                try (OutputStream stream = resolver.openOutputStream(item)) {
                    if (stream == null) throw new IOException("无法写入图片");
                    stream.write(png);
                }
                values.clear();
                values.put(android.provider.MediaStore.Images.Media.IS_PENDING, 0);
                resolver.update(item, values, null, null);
                runOnUiThread(() -> toast("已保存到相册 · 图片/来硬的"));
            } catch (IOException | RuntimeException error) {
                if (item != null) resolver.delete(item, null, null);
                runOnUiThread(() -> {
                    training.log("保存图片失败 · " + error.getClass().getSimpleName());
                    toast("保存图片失败");
                });
            }
        }, "save-image").start();
    }

    @SuppressWarnings("deprecation")
    private void selectBackup() {
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                .setType("*/*").putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"application/json", "text/plain", "application/octet-stream"});
        startActivityForResult(intent, IMPORT_DATA);
    }

    private void restoreText(String text) {
        try {
            Backup.Restore restore = Backup.read(new JSONObject(text), training.store.sessions(), training.store.templates());
            int workouts = training.store.restore(restore);
            int previousGyms = personal.gyms().getJSONArray("items").length();
            int days = personal.restore(restore.personal());
            int gyms = personal.gyms().getJSONArray("items").length() - previousGyms;
            training.log("恢复备份 · 训练 " + workouts + " · 计划 " + restore.templates().size()
                    + " · 身体记录 " + days + " · 跳过 " + restore.skipped());
            if (workouts + days + restore.templates().size() > 0) CloudSync.changed(this);
            sendState();
            toast(workouts + days + gyms + restore.templates().size() == 0 ? "备份里没有本机缺少的记录"
                    : "已补充 " + workouts + " 次训练、" + restore.templates().size() + " 个计划、" + days + " 条身体记录"
                    + (gyms > 0 ? "、" + gyms + " 个场地" : ""));
        } catch (JSONException | RuntimeException error) {
            training.log("恢复备份失败 · " + error.getClass().getSimpleName()
                    + (error.getMessage() == null ? "" : " · " + error.getMessage()));
            toast(error instanceof IllegalArgumentException && error.getMessage() != null ? error.getMessage() : "备份文件无法识别");
        }
    }

    private void importData(Uri source) {
        toast("正在读取备份");
        new Thread(() -> {
            String text;
            try (java.io.InputStream stream = getContentResolver().openInputStream(source)) {
                if (stream == null) throw new IOException("无法打开备份文件");
                java.io.ByteArrayOutputStream bytes = new java.io.ByteArrayOutputStream();
                byte[] buffer = new byte[64 * 1024];
                for (int read; (read = stream.read(buffer)) != -1; ) {
                    bytes.write(buffer, 0, read);
                    if (bytes.size() > Backup.MAX_BYTES) throw new IOException("备份文件过大");
                }
                text = bytes.toString(StandardCharsets.UTF_8.name());
            } catch (IOException | RuntimeException error) {
                runOnUiThread(() -> {
                    training.log("读取备份失败 · " + error.getClass().getSimpleName());
                    toast("无法读取备份文件");
                });
                return;
            }
            runOnUiThread(() -> {
                if (isDestroyed()) return;
                restoreText(text);
            });
        }, "import-backup").start();
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        byte[] image = request == SAVE_IMAGE ? pendingImage : null;
        if(request==READ_CSV||request==WRITE_CSV){
            String text=pendingCsv;
            if(request==WRITE_CSV)pendingCsv=null;
            if(result!=RESULT_OK||data==null||data.getData()==null)return;
            Uri file=data.getData();
            if(request==WRITE_CSV){
                if(text!=null)writeDocument(file,text.getBytes(StandardCharsets.UTF_8),"已导出 CSV","导出失败","export-csv");
                return;
            }
            new Thread(()->{
                try {
                    String csv=new String(RemoteIO.read(getContentResolver().openInputStream(file),4*1024*1024),StandardCharsets.UTF_8);
                    runOnUiThread(()->{if(!isDestroyed()) web.evaluateJavascript("window.strengthCsv("+JSONObject.quote(csv)+")",null);});
                }catch(Exception error){runOnUiThread(()->toast("无法打开文件，请选用 4 MB 以内的 UTF-8 CSV"));}
            }).start();
            return;
        }
        if (request == SAVE_IMAGE) pendingImage = null;
        if (request == TAKE_PHOTO) {
            // The camera returns no data: the photo, if any, is in the capture file.
            File capture = CameraProvider.file(this);
            if (result != RESULT_OK || !capture.isFile() || capture.length() == 0) { capture.delete(); return; }
            savePhotos(List.of(() -> new java.io.FileInputStream(capture)), List.of(), System.currentTimeMillis(), capture::delete);
            return;
        }
        if (request == CUSTOM_MEDIA_PHOTO || request == CUSTOM_MEDIA_VIDEO) {
            // Like TAKE_PHOTO: the camera writes into the capture file and returns no data.
            File capture = CameraProvider.file(this, request == CUSTOM_MEDIA_VIDEO ? CameraProvider.VIDEO : "capture.jpg");
            String key = pendingMediaKey();
            if (result != RESULT_OK || !CustomMedia.validKey(key)) { capture.delete(); return; }
            if (capture.isFile() && capture.length() > 0) {
                saveCustomMedia(key, () -> new java.io.FileInputStream(capture), capture::delete);
            } else if (data != null && data.getData() != null) {
                // Some camera apps ignore EXTRA_OUTPUT (mostly for video) and hand back their own file instead.
                Uri returned = data.getData();
                capture.delete();
                saveCustomMedia(key, () -> {
                    java.io.InputStream in = getContentResolver().openInputStream(returned);
                    if (in == null) throw new IOException("unreadable");
                    return in;
                }, null);
            } else {
                capture.delete();
            }
            return;
        }
        if (request == CUSTOM_MEDIA_PICK) {
            String key = pendingMediaKey();
            if (result != RESULT_OK || data == null || data.getData() == null || !CustomMedia.validKey(key)) return;
            Uri picked = data.getData();
            saveCustomMedia(key, () -> {
                java.io.InputStream in = getContentResolver().openInputStream(picked);
                if (in == null) throw new IOException("unreadable");
                return in;
            }, null);
            return;
        }
        if (request == PICK_PHOTOS) {
            if (result != RESULT_OK || data == null) return;
            List<Uri> picked = new java.util.ArrayList<>();
            ClipData clip = data.getClipData();
            if (clip != null) for (int i = 0; i < clip.getItemCount() && picked.size() < MAX_PICKED_PHOTOS; i++) picked.add(clip.getItemAt(i).getUri());
            else if (data.getData() != null) picked.add(data.getData());
            if (!picked.isEmpty()) savePhotos(List.of(), picked, 0, null);
            return;
        }
        if (result != RESULT_OK || data == null || data.getData() == null) return;
        Uri destination = data.getData();
        if (request == SAVE_IMAGE) {
            if (image != null) writeDocument(destination, image, "图片已保存", "保存图片失败", "save-image");
            return;
        }
        if (request == EXPORT_DATA) { exportData(destination); return; }
        if (request == IMPORT_DATA) { importData(destination); return; }
        if (request != EXPORT_LOG) return;
        String log = "来硬的诊断日志\n当前手表状态：" + training.link.status() + "\n\n" +
                String.join("\n", training.logs) + "\n";
        writeDocument(destination, log.getBytes(StandardCharsets.UTF_8), "日志已导出", "日志导出失败", "export-diagnostics");
    }
}
