package com.strengthvela.training;

import android.app.Service;
import android.content.Intent;
import android.os.IBinder;

public final class TrainingService extends Service {
    private Training training;

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        training = Training.get(this);
        if (!training.state.active()) {
            stopSelf();
            return START_NOT_STICKY;
        }
        try {
            // Same id as the workout card, so the service adds no second notification.
            startForeground(WorkoutNotification.ID, training.foregroundNotification());
        } catch (SecurityException | IllegalStateException error) {
            training.log("锁屏同步服务启动失败 · " + error.getClass().getSimpleName());
            stopSelf();
            return START_NOT_STICKY;
        }
        if (!training.serviceRunning) {
            training.log("后台同步服务已启动 · " + MainActivity.backgroundStatus(this));
        }
        training.serviceRunning = true;
        training.updateLink();
        training.refreshNotification();
        return START_STICKY;
    }

    @Override public void onDestroy() {
        if (training != null) {
            if (training.serviceRunning) training.log("后台同步服务已停止");
            training.serviceRunning = false;
            training.updateLink();
            training.refreshNotification();
        }
        super.onDestroy();
    }

    @Override public IBinder onBind(Intent intent) { return null; }
}
