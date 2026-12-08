package com.strengthvela.training;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.os.IBinder;

public final class TrainingService extends Service {
    private static final String CHANNEL = "training";
    private Training training;

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        training = Training.get(this);
        if (!training.state.active()) {
            stopSelf();
            return START_NOT_STICKY;
        }
        NotificationManager manager = getSystemService(NotificationManager.class);
        manager.createNotificationChannel(new NotificationChannel(CHANNEL, "训练同步",
                NotificationManager.IMPORTANCE_LOW));
        AppTheme theme = training.currentTheme();
        Notification notification = buildNotification(this, theme);
        try {
            startForeground(1, notification);
        } catch (SecurityException | IllegalStateException error) {
            training.log("锁屏同步服务启动失败 · " + error.getClass().getSimpleName());
            stopSelf();
            return START_NOT_STICKY;
        }
        training.serviceRunning = true;
        training.updateLink();
        training.refreshRestNotification();
        return START_STICKY;
    }

    @Override public void onDestroy() {
        if (training != null) {
            training.serviceRunning = false;
            training.updateLink();
        }
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent intent) { return null; }

    static void refreshTheme(android.content.Context context, AppTheme theme) {
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        if (manager == null) return;
        try {
            manager.notify(1, buildNotification(context, theme));
        } catch (SecurityException ignored) {}
    }

    private static Notification buildNotification(android.content.Context context, AppTheme theme) {
        PendingIntent open = PendingIntent.getActivity(context, 0, new Intent(context, MainActivity.class),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        return new Notification.Builder(context, CHANNEL)
                .setSmallIcon(R.drawable.ic_training)
                .setColor((theme == null ? AppTheme.of(null) : theme).accent)
                .setContentTitle("力量训练进行中")
                .setContentText("保持与手表同步，点此返回训练")
                .setContentIntent(open).setOnlyAlertOnce(true).setOngoing(true).build();
    }
}
