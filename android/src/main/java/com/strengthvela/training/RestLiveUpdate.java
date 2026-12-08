package com.strengthvela.training;

import android.app.Notification;
import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.drawable.Icon;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;

import java.util.List;

/**
 * Android 16 Live Update for the rest timer. HyperOS 3 shows promoted ongoing notifications on the
 * Super Island without Xiaomi's focus-notification grant; the island's layout and colours stay
 * system-drawn. Promotion keys are written as extras and the status APIs are read reflectively,
 * because some SDK 36 builds ship them only in the 36.1 stubs.
 */
final class RestLiveUpdate {
    static final String EXTRA_REQUEST_PROMOTED_ONGOING = "android.requestPromotedOngoing";
    static final String EXTRA_SHORT_CRITICAL_TEXT = "android.shortCriticalText";
    static final int PROGRESS_MAX = 1000;
    private static final int AMBER = 0xffff9f0a;

    private RestLiveUpdate() {}

    static boolean supported() { return Build.VERSION.SDK_INT >= Build.VERSION_CODES.BAKLAVA; }

    /**
     * HyperOS puts the small icon on the left of the collapsed island and, on the right, the short
     * critical text, falling back to the content title. It ignores the chronometer there, so the
     * remaining time is written as text and the card is reposted every second (see RestSnapshot).
     */
    static Bundle extras(RestSnapshot rest, long now) {
        Bundle extras = new Bundle();
        extras.putBoolean(EXTRA_REQUEST_PROMOTED_ONGOING, true);
        extras.putString(EXTRA_SHORT_CRITICAL_TEXT, rest.remainingText(now));
        return extras;
    }

    /** Collapsed: timer icon + remaining time. Expanded: next set, themed rest bar, ±10 s / skip. */
    static void apply(Context context, Notification.Builder notification, RestSnapshot rest, long now, int restColor) {
        if (!supported()) return;
        notification.setContentTitle(rest.liveTitle()).setContentText(rest.nextDetail()).setSubText("组间休息")
                .addExtras(extras(rest, now));
        notification.setStyle(new Notification.ProgressStyle()
                .setStyledByProgress(true)
                .setProgressSegments(List.of(new Notification.ProgressStyle.Segment(PROGRESS_MAX).setColor(restColor)))
                .setProgress(rest.progressPermille(now))
                .setProgressStartIcon(Icon.createWithResource(context, R.drawable.ic_rest_timer))
                .setProgressEndIcon(Icon.createWithResource(context, R.drawable.ic_launcher_foreground)));
    }

    static String status(Context context) {
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        if (!manager.areNotificationsEnabled()) return "超级岛 · 应用通知权限未开启";
        if (!supported()) return "超级岛 · 需要 Android 16，当前使用普通休息通知";
        if (Boolean.FALSE.equals(canPostPromoted(manager))) return "超级岛 · 杠迹的「实时动态」已在系统设置关闭";
        return "超级岛 · 已请求 Android 16 实时更新，是否上岛由系统决定";
    }

    /** null when the platform cannot answer. */
    static Boolean canPostPromoted(NotificationManager manager) {
        try {
            return (Boolean) NotificationManager.class.getMethod("canPostPromotedNotifications").invoke(manager);
        } catch (ReflectiveOperationException | RuntimeException unavailable) {
            return null;
        }
    }

    /** Whether the system actually promoted a posted notification; null when unknown. */
    static Boolean promoted(Notification notification) {
        try {
            int flag = Notification.class.getField("FLAG_PROMOTED_ONGOING").getInt(null);
            return (notification.flags & flag) != 0;
        } catch (ReflectiveOperationException | RuntimeException unavailable) {
            return null;
        }
    }

    static Intent settings(Context context) {
        String action = Settings.ACTION_APP_NOTIFICATION_SETTINGS;
        try {
            action = (String) Settings.class.getField("ACTION_APP_NOTIFICATION_PROMOTION_SETTINGS").get(null);
        } catch (ReflectiveOperationException | RuntimeException ignored) {
            // Older platforms: the app's notification page is the closest place to turn it back on.
        }
        return new Intent(action).putExtra(Settings.EXTRA_APP_PACKAGE, context.getPackageName());
    }
}
