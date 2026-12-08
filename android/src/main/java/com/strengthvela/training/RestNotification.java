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

final class RestNotification {
    static final String OPEN_WORKOUT = "openWorkout";
    private static final String CHANNEL = "workout_rest";
    private static final int ID = 2;
    private static final int AMBER = 0xffff9f0a;
    private final Context app;
    private final NotificationManager manager;
    private RestSnapshot posted;
    private boolean postedAsIsland;

    RestNotification(Context app) {
        this.app = app;
        manager = app.getSystemService(NotificationManager.class);
    }

    void update(Workout workout) {
        long now = System.currentTimeMillis();
        RestSnapshot rest = RestSnapshot.from(workout, now);
        if (rest == null) {
            if (posted != null) manager.cancel(ID);
            posted = null;
            return;
        }
        if ((Build.VERSION.SDK_INT >= 33
                && app.checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED)
                || !manager.areNotificationsEnabled()) {
            posted = null;
            return;
        }
        boolean island = XiaomiRestIsland.supported(app);
        if (rest.equals(posted) && island == postedAsIsland) return;

        NotificationChannel channel = new NotificationChannel(CHANNEL, "组间休息", NotificationManager.IMPORTANCE_DEFAULT);
        channel.setSound(null, null);
        channel.enableVibration(false);
        manager.createNotificationChannel(channel);

        Intent open = new Intent(app, MainActivity.class).putExtra(OPEN_WORKOUT, true)
                .addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent content = PendingIntent.getActivity(app, ID, open, PendingIntent.FLAG_IMMUTABLE);
        Notification.Action skip = action(rest, 0, "跳过", R.drawable.ic_rest_skip);
        Notification.Builder notification = new Notification.Builder(app, CHANNEL)
                .setSmallIcon(R.drawable.ic_rest_timer).setColor(AMBER)
                .setGroup(CHANNEL)
                .setContentTitle("组间休息").setContentText(rest.nextTitle() + " · " + rest.nextDetail())
                .setStyle(new Notification.BigTextStyle().bigText(
                        (rest.groupNumber() == 0 ? "" : "下一组 · ") + rest.nextTitle() + "\n" + rest.nextDetail()))
                .setContentIntent(content).setWhen(rest.deadline()).setShowWhen(true)
                .setUsesChronometer(true).setChronometerCountDown(true).setTimeoutAfter(rest.deadline() - now)
                .setOnlyAlertOnce(true).setOngoing(true).setVisibility(Notification.VISIBILITY_PRIVATE)
                .addAction(action(rest, -10, "−10 秒", R.drawable.ic_rest_minus))
                .addAction(action(rest, 10, "+10 秒", R.drawable.ic_rest_plus))
                .addAction(skip);
        if (island) XiaomiRestIsland.add(app, notification, rest, now, skip);
        try {
            manager.notify(ID, notification.build());
            posted = rest;
            postedAsIsland = island;
        } catch (SecurityException ignored) {
            // Permission may have been revoked between the check and the post.
            posted = null;
        }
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
