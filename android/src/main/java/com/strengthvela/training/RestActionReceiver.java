package com.strengthvela.training;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

public final class RestActionReceiver extends BroadcastReceiver {
    static final String DISMISSED = "dismissed";

    @Override public void onReceive(Context context, Intent intent) {
        Training training = Training.get(context);
        if (intent.getBooleanExtra(DISMISSED, false)) {
            training.notificationDismissed(intent.getStringExtra("key"));
            return;
        }
        long token = intent.getLongExtra("token", 0);
        RestSnapshot rest = RestSnapshot.from(training.state, System.currentTimeMillis());
        int value = intent.getIntExtra("value", Integer.MIN_VALUE);
        String session = intent.getStringExtra("session");
        if (rest != null && rest.matchesAction(session, token, value)) {
            training.editSet(session, 0, "rest", 0, value, token);
        }
    }
}
