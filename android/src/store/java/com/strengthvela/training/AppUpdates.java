package com.strengthvela.training;

import java.util.function.BooleanSupplier;
import java.util.function.Consumer;
import org.json.JSONObject;

/** Reserved for an approved market-specific update SDK. No APK installer in this distribution. */
final class AppUpdates {
    static final String CHANNEL = "store";
    AppUpdates(MainActivity activity, String version, BooleanSupplier training, Consumer<JSONObject> emit) {}
    void resume() {}
    void stop() {}
    void command(String op) {}
}
