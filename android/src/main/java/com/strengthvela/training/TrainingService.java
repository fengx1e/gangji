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
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class),
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        Notification notification = new Notification.Builder(this, CHANNEL)
                .setSmallIcon(R.drawable.ic_training)
                .setContentTitle("力量训练进行中")
                .setContentText("保持与手表同步，点此返回训练")
                .setContentIntent(open).setOnlyAlertOnce(true).setOngoing(true).build();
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
}
