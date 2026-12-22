package com.laiyingde.training;

import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.util.Log;

import org.json.JSONException;
import org.json.JSONArray;
import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.ArrayDeque;
import java.util.Date;
import java.util.Locale;
import java.util.function.Consumer;

/** Process-wide coordinator. UI, service and SDK callbacks enter on the main thread. */
final class Training implements XiaomiLink.Listener {
    private static final int MAX_LOG_ENTRIES = 120;
    private static final int MAX_LOG_LINE_LENGTH = 320;
    private static final int MAX_LOG_BYTES = 64 * 1024;
    private static Training instance;
    final WorkoutStore store;
    final WatchLink link;
    final ArrayDeque<String> logs = new ArrayDeque<>();
    private final Handler main = new Handler(Looper.getMainLooper());
    private final Context app;
    private final WorkoutNotification notification;
    private final PersonalData personalData;
    private final SharedPreferences diagnostics;
    /** A workout the watch saved, waiting for the phone to offer "update plan / share" (session, or absent). */
    private final SharedPreferences review;
    private final Runnable persistLogs = this::writeLogs;
    private final Runnable stopAfterFinish = this::stopFinishedService;
    private final Runnable cueDeadline = this::refreshNotification;
    private final RestCue cue = new RestCue();
    private final Runnable restTick = this::refreshNotification;
    Workout state;
    private Workout previous;
    // Full updates are reserved for data outside the active workout (archive, import, sync).
    interface Observer { void update(boolean full); }
    Observer observer;
    long logRevision;
    boolean serviceRunning;
    long confirmedRevision = -1;
    private int watchPending = -1;
    private final LateSets lateSets = new LateSets();
    private String launchSession = "";
    private long launchBefore;
    private final WatchPlans.Parts watchParts = new WatchPlans.Parts();
    private long messageId = System.currentTimeMillis();
    private long lastLaunchAttempt;
    private long reconnectId;
    private boolean triedManualLaunch;
    private Consumer<Boolean> reconnectResult;
    private final Runnable reconnectTimeout = this::reconnectTimedOut;
    private final Runnable repairListener;
    private final SimpleDateFormat time = new SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.ROOT);

    static Training get(Context context) {
        if (instance == null) instance = new Training(context.getApplicationContext());
        return instance;
    }

    private Training(Context app) {
        this.app = app;
        personalData = new PersonalData(app);
        notification = new WorkoutNotification(app);
        store = new WorkoutStore(app);
        state = store.load();
        link = new WatchLink(app, main, this);
        repairListener = link::repairSilentListener;
        diagnostics = app.getSharedPreferences("diagnostics", Context.MODE_PRIVATE);
        review = app.getSharedPreferences("review", Context.MODE_PRIVATE);
        String savedLogs = diagnostics.getString("entries", "[]");
        try {
            JSONArray history = new JSONArray(savedLogs);
            for (int i = 0; i < Math.min(history.length(), MAX_LOG_ENTRIES); i++) {
                String line = history.getString(i);
                logs.addLast(line.substring(0, Math.min(line.length(), MAX_LOG_LINE_LENGTH)));
            }
        } catch (JSONException ignored) { logs.clear(); }
        if (!boundedLogs().equals(savedLogs)) writeLogs();
    }

    /** The link keeps polling for the whole workout, not only while the app is on screen. */
    void updateLink() {
        boolean wanted = observer != null || serviceRunning || state.active();
        if (wanted == link.running()) return;
        if (wanted) link.start();
        else link.stop();
    }

    /** One diagnostic line per app switch during a workout: what keeps the watch reachable now. */
    void visibility(boolean visible) {
        if (visible) link.foreground();
        if (!state.active()) return;
        log((visible ? "应用回到前台" : "应用切到后台") + " · 后台服务" + (serviceRunning ? "运行中" : "未运行")
                + " · " + linkStatus());
    }

    AppTheme currentTheme() {
        return AppTheme.resolve(personalData.theme(), night(app));
    }

    /** Whether the system is in dark mode now, for themes that follow it. */
    static boolean night(Context context) {
        int mode = context.getResources().getConfiguration().uiMode & android.content.res.Configuration.UI_MODE_NIGHT_MASK;
        return mode == android.content.res.Configuration.UI_MODE_NIGHT_YES;
    }

    void onThemeChanged() {
        AppTheme theme = currentTheme();
        refreshNotification();
        publish(null);
    }

    void refreshNotification() {
        main.removeCallbacks(restTick);
        try {
            long now=System.currentTimeMillis();
            main.removeCallbacks(cueDeadline);
            if (state.active() && state.restUntil>now) main.postDelayed(cueDeadline,state.restUntil-now);
            try { cue.update(app,state,personalData.alert(),now); }
            catch (RuntimeException ignored) { Log.w("LaiYingDe","手机提醒不可用"); }
            long next = notification.update(state, currentTheme(), serviceRunning);
            String note = notification.takeNote();
            if (note != null) log(note);
            // Redrawn each second for the Live Update text, and once when the rest ends to show the next set.
            if (next > 0) main.postDelayed(restTick, next);
        } catch (RuntimeException error) {
            Log.w("LaiYingDe", "训练通知更新失败", error);
        }
    }

    android.app.Notification foregroundNotification() {
        return notification.build(state, currentTheme(), System.currentTimeMillis());
    }

    void notificationDismissed(String key) { notification.dismissed(key); }

    void start(JSONObject template) {
        if (state.active()) return;
        Workout next = WorkoutStore.copy(state);
        next.start(template, System.currentTimeMillis());
        if (persist(next, null, null, false)) {
            main.removeCallbacks(stopAfterFinish);
            launchSession = state.session;
            launchBefore = SystemClock.elapsedRealtime() + 12_000;
            publish(null);
            tryLaunch();
            if (!launchSession.isEmpty()) link.refresh();
        }
    }

    void end(boolean archive, boolean updateTemplate) {
        if (!state.active()) return;
        Workout next = WorkoutStore.copy(state);
        next.end(System.currentTimeMillis(), archive);
        if (persist(next, null, null, archive, updateTemplate && next.templateId > 0 ? next.template() : null)) {
            finishCommitted();
            publish(null);
        }
    }

    /** Session of a workout the watch saved that the phone has not shown yet, or "". */
    String watchFinished() { return review.getString("watchFinished", ""); }

    void watchFinishedSeen(String session) {
        if (!session.isEmpty() && session.equals(watchFinished())) review.edit().remove("watchFinished").apply();
    }

    private void finishCommitted() {
        launchSession = "";
        // Keep the SDK alive while the final snapshot reaches the watch, even if the phone is locked.
        main.removeCallbacks(stopAfterFinish);
        if (serviceRunning) main.postDelayed(stopAfterFinish, 20_000);
    }

    private void stopFinishedService() {
        main.removeCallbacks(stopAfterFinish);
        if (serviceRunning && !state.active()) app.stopService(new Intent(app, TrainingService.class));
    }

    void selectWatch(android.bluetooth.BluetoothDevice device) {
        if (reconnectResult != null) finishReconnect(false, "正在切换手表");
        watchPending = -1;
        link.select(device);
        updateLink();
    }

    void reconnect(Consumer<Boolean> result) {
        if (reconnectResult != null) return;
        reconnectResult = result;
        reconnectId = ++messageId;
        triedManualLaunch = false;
        confirmedRevision = -1;
        main.postDelayed(reconnectTimeout, 20_000);
        main.postDelayed(repairListener, 8_000);
        link.beginManual();
        log("发起手表连接");
        publish(null);
    }

    private String linkStatus() { return link.status(); }

    private void reconnectTimedOut() {
        if (link.hasSilentListener()) log("手表节点在线但没有应用消息 · 可在系统设置强行停止小米运动健康，重新打开后再连接");
        finishReconnect(false, "等待手表回执超时 · " + linkStatus());
    }

    private void finishReconnect(boolean success, String detail) {
        Consumer<Boolean> result = reconnectResult;
        if (result == null) return;
        reconnectResult = null;
        reconnectId = 0;
        main.removeCallbacks(reconnectTimeout);
        main.removeCallbacks(repairListener);
        link.endManual();
        log((success ? "手表连接成功 · " : "手表连接失败 · ") + detail);
        result.accept(success);
    }

    void undo(JSONObject command) throws JSONException {
        Workout restored = state.undo(previous, command, System.currentTimeMillis());
        if (persist(restored, null, null, false)) {
            previous = null;
            publish(null);
        }
    }

    void structure(JSONObject data) {
        if (!state.session.equals(data.optString("session"))) return;
        Workout next = WorkoutStore.copy(state);
        String result = next.structure(data);
        if (result.equals(Workout.OK) && persist(next, null, null, false)) publish(null);
        else if (!result.equals(Workout.OK)) log("训练操作未保存 · " + result);
    }

    void editSet(String session, int row, String type, int expected, int value, long token) {
        long now = System.currentTimeMillis();
        JSONObject op = Wire.object("epoch", state.epoch, "session", session, "op", type,
                "i", row, "expected", expected, "value", value, "at", now, "token", token);
        Workout next = WorkoutStore.copy(state);
        String result = next.apply(op, now);
        if (!result.equals(Workout.OK)) {
            log("手机操作未保存 · " + result);
            return;
        }
        if (next.rev != state.rev && persist(next, null, null, false)) publish(null);
    }

    @Override public void receive(String json) {
        try {
            JSONObject frame = new JSONObject(json);
            if (Wire.integer(frame, "v", -1) != Wire.VERSION) {
                String detail = "手表协议 v" + frame.optInt("v", -1) + " 与手机 v" + Wire.VERSION +
                        " 不匹配，请覆盖安装新版 RPK";
                if (reconnectResult != null) finishReconnect(false, detail);
                else if (logs.isEmpty() || !logs.peekFirst().endsWith(detail)) log(detail);
                return;
            }
            switch (frame.optString("type")) {
                case "hello" -> {
                    link.received();
                    notePending(Wire.integer(frame, "pending", -1));
                    lateSets.heard(frame, state.epoch);
                    if (state.epoch.equals(frame.optString("epoch"))) {
                        long seen = frame.optLong("seen", -1);
                        if (seen > confirmedRevision && seen <= state.rev) {
                            confirmedRevision = seen;
                            log("手表已收到状态 · v" + seen);
                        }
                        if (reconnectResult != null && seen == state.rev
                                && (frame.optLong("request") == reconnectId || !frame.has("request"))) {
                            finishReconnect(true, "手表确认训练状态 v" + seen);
                        }
                        if (frame.optBoolean("receipt") && seen == state.rev && !state.active()) {
                            stopFinishedService();
                        }
                    }
                    if (!frame.optBoolean("receipt")) publish(null, frame);
                }
                case "archive" -> acceptIndependent(frame);
                case "archivePart" -> {
                    JSONObject item = watchParts.take(frame);
                    if (item != null) acceptIndependent(item);
                }
                case "event" -> accept(frame);
                default -> log("收到未知手表消息");
            }
        } catch (JSONException error) {
            log("手表消息不是有效 JSON");
        }
    }

    private void acceptIndependent(JSONObject frame) throws JSONException {
        String session=frame.getString("session");
        if(!session.matches("manual_watch_[a-z0-9_]{5,36}")||frame.has("expected")||frame.has("remove"))return;
        if(store.historyEntry(session)==null){
            try {
                store.journal(new JSONArray().put(frame));
            } catch (RuntimeException error) {
                log("独立训练暂未写入，请检查手表时间和存储空间");
                return; // Keep the watch copy pending until a successful commit.
            }
            CloudSync.changed(app);
            notifyPage(true);
        }
        publish(Wire.object("archive",session));
    }

    private void notePending(int pending) {
        if (pending < 0 || pending == watchPending) return;
        if (pending > 0) log("手表有 " + pending + " 条操作待同步");
        else if (watchPending > 0) log("手表待同步操作已清空");
        watchPending = pending;
    }

    private void accept(JSONObject frame) {
        String client = frame.optString("client");
        long seq = Wire.sequence(frame);
        if (seq < 0 || !client.matches("[a-z0-9-]{8,48}")) {
            log("手表事件标识无效");
            return;
        }
        link.received();
        WorkoutStore.Receipt previous = store.receipt(client);
        String result;
        if (seq <= previous.seq()) {
            result = seq == previous.seq() ? previous.result() : "duplicate";
            log("手表重试事件 · #" + seq);
        } else if (savedAlready(frame)) {
            result = acceptLate(frame, client, seq);
            if (result == null) return; // Not stored: the watch keeps the tap and tries again.
        } else {
            Workout next = WorkoutStore.copy(state);
            result = next.apply(frame, System.currentTimeMillis());
            boolean ended = state.active() && !next.active();
            boolean archive = ended && frame.optInt("value") == 1;
            if (!persist(next, client, new WorkoutStore.Receipt(seq, result), archive)) return;
            if (ended) finishCommitted();
            long now = System.currentTimeMillis();
            long lag = Math.max(0, now - frame.optLong("at", now)) / 1000;
            String rest = state.restUntil > now ? " · 休息剩余 " + (state.restUntil - now + 999) / 1000 + " 秒" : "";
            log("手表事件 · " + frame.optString("op") + " #" + seq + " · " + result
                    + (lag >= 5 ? " · 延迟 " + lag + " 秒送达" : "") + rest);
        }
        publish(Wire.object("client", client, "seq", seq, "result", result), null, LateSets.moreAfter(frame));
    }

    private boolean savedAlready(JSONObject frame) {
        String session = frame.optString("session");
        return !session.isEmpty() && !(state.active() && state.session.equals(session)) && store.historyEntry(session) != null;
    }

    /** Adds a tap to the workout the phone has already saved. Null when it could not be stored. */
    private String acceptLate(JSONObject frame, String client, long seq) {
        Workout record = store.historyEntry(frame.optString("session"));
        boolean current = state.session.equals(record.session);
        long before = record.rev;
        String result = record.applyLate(frame, System.currentTimeMillis());
        boolean changed = record.rev != before;
        // The watch compares revisions, so the finished state must stay newer than anything it has seen.
        if (current) record.rev = Math.max(record.rev, state.rev);
        try {
            store.amend(record, current, client, new WorkoutStore.Receipt(seq, result));
        } catch (RuntimeException error) {
            log("训练写入失败 · " + error.getClass().getSimpleName());
            return null;
        }
        if (current) state = record;
        // Keep the link up while the rest of the queue follows.
        if (!state.active()) finishCommitted();
        log("手表补传 · " + frame.optString("op") + " #" + seq + " · " + result);
        if (changed) {
            CloudSync.changed(app);
            notifyPage(true);
        }
        return result;
    }

    private boolean persist(Workout next, String client, WorkoutStore.Receipt receipt, boolean archive) {
        return persist(next, client, receipt, archive, null);
    }

    private boolean persist(Workout next, String client, WorkoutStore.Receipt receipt, boolean archive, JSONObject template) {
        try {
            store.save(next, client, receipt, archive, template);
        } catch (RuntimeException error) {
            log("训练写入失败 · " + error.getClass().getSimpleName());
            return false;
        }
        // Publish the review marker together with the newly archived row.
        if (archive && client != null) review.edit().putString("watchFinished", next.session).apply();
        if(state.active()!=next.active()) TrainingWidget.update(app,store,next);
        previous = client == null && next.active() && state.active() && next.rev == state.rev + 1
                && next.pausedAt == 0 && state.pausedAt == 0 ? state : null;
        state = next;
        updateLink();
        refreshNotification();
        if (archive) CloudSync.changed(app);
        notifyPage(archive);
        return true;
    }

    void publish(JSONObject ack) { publish(ack, null); }

    private void publish(JSONObject ack, JSONObject hello) { publish(ack, hello, false); }

    /** `more`: this acknowledges a watch event that others may follow. */
    private void publish(JSONObject ack, JSONObject hello, boolean more) {
        if (!link.hasNode()) return;
        boolean hold = more || hello != null && lateSets.waiting();
        boolean unasked = ack == null && hello == null && !lateSets.clear(link.watchResponding());
        if (hold || unasked) {
            boolean saved = !state.active() && !state.session.isEmpty() && store.historyEntry(state.session) != null;
            // The next hello, at most seconds after the watch page opens, brings the finished state.
            if (saved && !hold) return;
            hold = saved;
        }
        long now = System.currentTimeMillis();
        AppTheme theme = currentTheme();
        JSONObject frame = Wire.object("v", Wire.VERSION, "type", "state", "at", now,
                "state", hold ? lateSets.frame(state) : state.wire(),
                "ack", ack == null ? JSONObject.NULL : ack, "request", reconnectId,
                "theme", theme.id, "watchTheme", theme.watchPalette(), "banter", personalData.banter());
        if (!state.active() && hello != null && hello.has("plansTag")) {
            JSONObject snapshot = WatchPlans.snapshot(store.templates(), personalData.tools().optJSONObject("watchPlans"), now);
            if (!snapshot.optString("tag").equals(hello.optString("plansTag"))) {
                Wire.put(frame, "library", snapshot);
            }
        }
        link.send(Wire.packets(frame.toString(), ++messageId));
    }

    @Override public void connected() {
        publish(null);
        tryLaunch();
    }

    @Override public void nodeChanged() {
        confirmedRevision = -1;
        triedManualLaunch = false;
        lateSets.forget();
    }

    void tryLaunch() {
        if (reconnectResult != null && !triedManualLaunch && link.hasNode()) {
            triedManualLaunch = true;
            launch(true);
        }
        if (SystemClock.elapsedRealtime() > launchBefore) launchSession = "";
        if (state.active() && state.session.equals(launchSession) && link.hasNode()) {
            if (!link.watchResponding()) launch(false);
            else launchSession = "";
        }
    }

    private void launch(boolean force) {
        long now = SystemClock.elapsedRealtime();
        if (!force && lastLaunchAttempt != 0 && now - lastLaunchAttempt < 2_000) return;
        launchSession = "";
        lastLaunchAttempt = now;
        link.openWatch();
    }

    @Override public void changed() { notifyPage(false); }

    private void notifyPage(boolean full) {
        tryLaunch();
        if (observer != null) observer.update(full);
    }

    @Override public void log(String text) {
        // A log line redraws the page through the observer; WebView calls are only allowed on the main thread.
        if (Looper.myLooper() != Looper.getMainLooper()) {
            main.post(() -> log(text));
            return;
        }
        String stamp = time.format(new Date()) + "  ";
        String item = text.substring(0, Math.min(text.length(), MAX_LOG_LINE_LENGTH - stamp.length()))
                .replace('\r', ' ').replace('\n', ' ');
        Log.i("LaiYingDe", item);
        logRevision++;
        logs.addFirst(stamp + item);
        boundedLogs();
        main.removeCallbacks(persistLogs);
        main.post(persistLogs);
        changed();
    }

    private String boundedLogs() {
        while (logs.size() > MAX_LOG_ENTRIES) logs.removeLast();
        String json = new JSONArray(logs).toString();
        while (json.getBytes(StandardCharsets.UTF_8).length > MAX_LOG_BYTES) {
            logs.removeLast();
            json = new JSONArray(logs).toString();
        }
        return json;
    }

    private void writeLogs() { diagnostics.edit().putString("entries", boundedLogs()).apply(); }
}
