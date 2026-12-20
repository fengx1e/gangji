package com.strengthvela.training;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Fires the training-day reminder, and sets the alarm again after a reboot, an update or a clock change. */
public final class ReminderReceiver extends BroadcastReceiver {
    @Override public void onReceive(Context context, Intent intent) {
        if (Reminders.FIRE.equals(intent.getAction())) {
            PendingResult pending = goAsync();
            new Thread(() -> {
                try { Reminders.fire(context.getApplicationContext()); } finally { pending.finish(); }
            }, "reminder").start();
        } else Reminders.schedule(context.getApplicationContext());
    }
}
