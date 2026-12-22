package com.strengthvela.training;

import android.Manifest;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.drawable.Icon;
import android.net.Uri;
import android.os.Build;
import android.service.notification.StatusBarNotification;

import org.json.JSONArray;

/**
 * The one ongoing card of a workout. It is also the foreground-service notification, so the phone keeps
 * a single entry: the rest countdown (Live Update on Android 16) between sets, the set to do otherwise.
 */
final class WorkoutNotification {
    static final String OPEN_WORKOUT = "openWorkout";
    static final int ID = 1;
    private static final int LEGACY_REST_ID = 2;
    private static final String CHANNEL = "workout_rest";
    private static final String LEGACY_CHANNEL = "training";
    private final Context app;
    private final NotificationManager manager;
    private String postedKey;
    private String postedSignature;
    private String dismissedKey;
    private long notedToken;
    private String note;

    WorkoutNotification(Context app) {
        this.app = app;
        manager = app.getSystemService(NotificationManager.class);
        // 0.3.1 and earlier posted the rest card separately and gave the service its own channel.
        manager.cancel(LEGACY_REST_ID);
        try {
            manager.deleteNotificationChannel(LEGACY_CHANNEL);
        } catch (SecurityException stillInUse) {
            // A foreground service of the old version still holds it; it goes with the next upgrade.
        }
    }

    private void ensureChannel() {
        NotificationChannel channel = new NotificationChannel(CHANNEL, Lang.of(app).t("训练进行中"), NotificationManager.IMPORTANCE_DEFAULT);
        channel.setDescription("训练时常驻一条：组间休息倒计时，或接下来要做的一组");
        channel.setSound(null, null);
        channel.enableVibration(false);
        manager.createNotificationChannel(channel);
    }

    /**
     * Posts, updates or clears the card.
     * @param keep the foreground service still runs, so a finished workout shows a closing line instead
     * @return delay until the card must be redrawn (next second of a Live Update, or the end of a rest); 0 for none
     */
    long update(Workout workout, AppTheme theme, boolean keep) {
        long now = System.currentTimeMillis();
        if (!workout.active() && !keep) {
            if (postedKey != null) manager.cancel(ID);
            postedKey = null;
            postedSignature = null;
            return 0;
        }
        if ((Build.VERSION.SDK_INT >= 33
                && app.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                || !manager.areNotificationsEnabled()) {
            postedKey = null;
            postedSignature = null;
            return 0;
        }
        RestSnapshot rest = RestSnapshot.from(workout, now);
        boolean live = rest != null && RestLiveUpdate.supported();
        long refresh = rest == null ? 0 : live ? rest.nextSecondIn(now) : rest.deadline() - now + 20;
        String key = key(workout, rest);
        // Live Update guidance: a card the user swiped away stays gone until its content moves on.
        if (key.equals(dismissedKey)) return refresh;
        String signature = key + '|' + (theme == null ? "" : theme.id) + '|' + (live ? rest.remainingText(now) : "")
                + '|' + summary(workout) + '|' + detail(workout) + '|' + progress(workout);
        if (signature.equals(postedSignature)) return refresh;
        try {
            manager.notify(ID, build(workout, theme, now));
            postedKey = key;
            postedSignature = signature;
        } catch (SecurityException ignored) {
            // Permission may have been revoked between the check and the post.
            postedKey = null;
            postedSignature = null;
            return 0;
        }
        if (live && rest.token() != notedToken) {
            notedToken = rest.token();
            note = promotionNote();
        }
        return refresh;
    }

    /** The card for the current state; also what the foreground service starts with. */
    Notification build(Workout workout, AppTheme theme, long now) {
        ensureChannel();
        AppTheme colors = theme == null ? AppTheme.of(null) : theme;
        Intent open = new Intent(app, MainActivity.class).putExtra(OPEN_WORKOUT, true)
                .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent content = PendingIntent.getActivity(app, ID, open,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        RestSnapshot rest = RestSnapshot.from(workout, now);
        Notification.Builder card = new Notification.Builder(app, CHANNEL)
                .setContentIntent(content).setDeleteIntent(dismissIntent(key(workout, rest)))
                .setOnlyAlertOnce(true).setOngoing(true).setVisibility(Notification.VISIBILITY_PRIVATE);
        if (rest != null) {
            card.setSmallIcon(R.drawable.ic_rest_timer).setColor(colors.rest)
                    .setWhen(rest.deadline()).setShowWhen(true)
                    .setUsesChronometer(true).setChronometerCountDown(true)
                    .addAction(action(rest, -10, "−10 秒", R.drawable.ic_rest_minus))
                    .addAction(action(rest, 10, "+10 秒", R.drawable.ic_rest_plus))
                    .addAction(action(rest, 0, "跳过", R.drawable.ic_rest_skip));
            if (RestLiveUpdate.supported()) {
                RestLiveUpdate.apply(app, card, rest, now, colors.rest);
            } else {
                card.setContentTitle("组间休息").setContentText(rest.nextTitle() + " · " + rest.nextDetail())
                        .setStyle(new Notification.BigTextStyle().bigText(
                                (rest.groupNumber() == 0 ? "" : "下一组 · ") + rest.nextTitle() + "\n" + rest.nextDetail()));
            }
            return Lang.localize(app, card.build());
        }
        card.setSmallIcon(R.drawable.ic_training).setColor(colors.accent);
        if (!workout.active()) {
            return Lang.localize(app, card.setContentTitle("训练已结束").setContentText("正在把结果同步到手表").build());
        }
        // The system counts the workout time up from the start, so this card needs no ticking.
        return Lang.localize(app, card.setContentTitle(summary(workout)).setContentText(detail(workout)).setSubText(progress(workout))
                .setWhen(workout.startedAt).setShowWhen(true).setUsesChronometer(true).build());
    }

    /** One diagnostic line per rest about whether the system promoted the card; null when nothing new. */
    String takeNote() {
        String value = note;
        note = null;
        return value;
    }

    void dismissed(String key) {
        if (key == null || !key.equals(postedKey)) return;
        dismissedKey = key;
        postedKey = null;
        postedSignature = null;
    }

    static String key(Workout workout, RestSnapshot rest) {
        if (!workout.active()) return "ended:" + workout.session;
        return rest != null ? "rest:" + rest.token() : "set:" + workout.session + ':' + workout.selected;
    }

    static String summary(Workout workout) {
        RestSnapshot next = RestSnapshot.next(workout);
        if (next == null) return "训练已结束";
        if (workout.moves.length() == 0) return "空白训练 · 在手机上添加动作";
        return next.groupNumber() == 0 ? "全部组已完成" : "当前 · " + next.exercise().trim();
    }

    static String detail(Workout workout) {
        RestSnapshot next = RestSnapshot.next(workout);
        if (next == null || workout.moves.length() == 0) return "";
        return next.groupNumber() == 0 ? "点此结束并保存训练" : next.nextDetail();
    }

    static String progress(Workout workout) {
        int done = 0, total = 0;
        for (int i = 0; i < workout.moves.length(); i++) {
            JSONArray sets = workout.moves.optJSONObject(i).optJSONArray("sets");
            for (int j = 0; j < sets.length(); j++) {
                total++;
                if (sets.optJSONArray(j).optInt(3) == 1) done++;
            }
        }
        return "已完成 " + done + "/" + total + " 组";
    }

    private String promotionNote() {
        for (StatusBarNotification active : manager.getActiveNotifications()) {
            if (active.getId() != ID) continue;
            Boolean promoted = RestLiveUpdate.promoted(active.getNotification());
            if (promoted == null) return null;
            return promoted ? "休息通知 · 系统已提升为实时更新" : "休息通知 · 系统未提升为实时更新，按普通通知显示";
        }
        return null;
    }

    private PendingIntent dismissIntent(String key) {
        Uri identity = new Uri.Builder().scheme("laiyingde-card").appendPath(key)
                .appendPath(RestActionReceiver.DISMISSED).build();
        Intent intent = new Intent(app, RestActionReceiver.class).setData(identity)
                .putExtra(RestActionReceiver.DISMISSED, true).putExtra("key", key);
        return PendingIntent.getBroadcast(app, 0, intent, PendingIntent.FLAG_IMMUTABLE);
    }

    private Notification.Action action(RestSnapshot rest, int value, String label, int icon) {
        // PendingIntent identity includes the rest token so an old card cannot operate on a new rest.
        Uri identity = new Uri.Builder().scheme("laiyingde-rest").appendPath(rest.session())
                .appendPath(String.valueOf(rest.token())).appendPath(String.valueOf(value)).build();
        Intent intent = new Intent(app, RestActionReceiver.class).setData(identity)
                .addFlags(Intent.FLAG_RECEIVER_FOREGROUND)
                .putExtra("session", rest.session()).putExtra("token", rest.token()).putExtra("value", value);
        PendingIntent pending = PendingIntent.getBroadcast(app, 0, intent, PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Action.Builder(Icon.createWithResource(app, icon), label, pending).build();
    }
}
