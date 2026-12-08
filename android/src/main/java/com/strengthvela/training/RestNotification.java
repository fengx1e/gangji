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

final class RestNotification {
    static final String OPEN_WORKOUT = "openWorkout";
    private static final String CHANNEL = "workout_rest";
    private static final int ID = 2;
    private final Context app;
    private final NotificationManager manager;
    private RestSnapshot posted;
    private String postedText;
    private int postedColor;
    private long dismissedToken;
    private long notedToken;
    private String note;

    RestNotification(Context app) {
        this.app = app;
        manager = app.getSystemService(NotificationManager.class);
    }

    /** @return delay until the Live Update's remaining-time text changes, or 0 for none. */
    long update(Workout workout, AppTheme theme) {
        int restColor = (theme == null ? AppTheme.of(null) : theme).rest;
        long now = System.currentTimeMillis();
        RestSnapshot rest = RestSnapshot.from(workout, now);
        if (rest == null) {
            if (posted != null) manager.cancel(ID);
            posted = null;
            return 0;
        }
        if ((Build.VERSION.SDK_INT >= 33
                && app.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                || !manager.areNotificationsEnabled()) {
            posted = null;
            return 0;
        }
        // Live Update guidance: a rest the user swiped away stays gone until the next rest.
        if (rest.token() == dismissedToken) return 0;
        boolean live = RestLiveUpdate.supported();
        long refresh = live ? rest.nextSecondIn(now) : 0;
        String text = live ? rest.remainingText(now) : null;
        if (rest.equals(posted) && restColor == postedColor && (!live || text.equals(postedText))) return refresh;

        NotificationChannel channel = new NotificationChannel(CHANNEL, "组间休息", NotificationManager.IMPORTANCE_DEFAULT);
        channel.setSound(null, null);
        channel.enableVibration(false);
        manager.createNotificationChannel(channel);

        Intent open = new Intent(app, MainActivity.class).putExtra(OPEN_WORKOUT, true)
                .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent content = PendingIntent.getActivity(app, ID, open, PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder notification = new Notification.Builder(app, CHANNEL)
                .setSmallIcon(R.drawable.ic_rest_timer).setColor(restColor)
                .setGroup(CHANNEL)
                .setContentIntent(content).setDeleteIntent(dismissIntent(rest))
                .setWhen(rest.deadline()).setShowWhen(true)
                .setUsesChronometer(true).setChronometerCountDown(true).setTimeoutAfter(rest.deadline() - now)
                .setOnlyAlertOnce(true).setOngoing(true).setVisibility(Notification.VISIBILITY_PRIVATE)
                .addAction(action(rest, -10, "−10 秒", R.drawable.ic_rest_minus))
                .addAction(action(rest, 10, "+10 秒", R.drawable.ic_rest_plus))
                .addAction(action(rest, 0, "跳过", R.drawable.ic_rest_skip));
        if (live) {
            RestLiveUpdate.apply(app, notification, rest, now, restColor);
        } else {
            notification.setContentTitle("组间休息").setContentText(rest.nextTitle() + " · " + rest.nextDetail())
                    .setStyle(new Notification.BigTextStyle().bigText(
                            (rest.groupNumber() == 0 ? "" : "下一组 · ") + rest.nextTitle() + "\n" + rest.nextDetail()));
        }
        try {
            manager.notify(ID, notification.build());
            posted = rest;
            postedText = text;
            postedColor = restColor;
        } catch (SecurityException ignored) {
            // Permission may have been revoked between the check and the post.
            posted = null;
            return 0;
        }
        if (live && rest.token() != notedToken) {
            notedToken = rest.token();
            note = promotionNote();
        }
        return refresh;
    }

    /** One diagnostic line per rest about whether the system promoted the card; null when nothing new. */
    String takeNote() {
        String value = note;
        note = null;
        return value;
    }

    void dismissed(long token) {
        dismissedToken = token;
        posted = null;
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

    private PendingIntent dismissIntent(RestSnapshot rest) {
        Uri identity = new Uri.Builder().scheme("gangji-rest").appendPath(rest.session())
                .appendPath(String.valueOf(rest.token())).appendPath(RestActionReceiver.DISMISSED).build();
        Intent intent = new Intent(app, RestActionReceiver.class).setData(identity)
                .putExtra(RestActionReceiver.DISMISSED, true).putExtra("token", rest.token());
        return PendingIntent.getBroadcast(app, 0, intent, PendingIntent.FLAG_IMMUTABLE);
    }

    private Notification.Action action(RestSnapshot rest, int value, String label, int icon) {
        // PendingIntent identity includes the rest token so an old card cannot operate on a new rest.
        Uri identity = new Uri.Builder().scheme("gangji-rest").appendPath(rest.session())
                .appendPath(String.valueOf(rest.token())).appendPath(String.valueOf(value)).build();
        Intent intent = new Intent(app, RestActionReceiver.class).setData(identity)
                .addFlags(Intent.FLAG_RECEIVER_FOREGROUND)
                .putExtra("session", rest.session()).putExtra("token", rest.token()).putExtra("value", value);
        PendingIntent pending = PendingIntent.getBroadcast(app, 0, intent, PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Action.Builder(Icon.createWithResource(app, icon), label, pending).build();
    }
}
