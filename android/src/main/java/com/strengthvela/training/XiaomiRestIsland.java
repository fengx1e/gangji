package com.strengthvela.training;

import android.app.Notification;
import android.content.Context;
import android.graphics.drawable.Icon;
import android.os.Bundle;
import android.provider.Settings;

import org.json.JSONObject;

final class XiaomiRestIsland {
    private static final String MARK = "miui.focus.pic_gangji";
    private static final String SKIP = "miui.focus.action_skip_rest";
    private static final String AMBER = "#FF9F0A";

    static boolean supported(Context context) {
        return !context.getString(R.string.xiaomi_island_app_id).isEmpty()
                && Settings.System.getInt(context.getContentResolver(), "notification_focus_protocol", 0) >= 3;
    }

    static void add(Context context, Notification.Builder notification, RestSnapshot rest, long now,
                    Notification.Action skip) {
        Bundle pics = new Bundle();
        pics.putParcelable(MARK, Icon.createWithResource(context, R.drawable.ic_launcher_foreground));
        Bundle actions = new Bundle();
        actions.putParcelable(SKIP, skip);
        Bundle extras = new Bundle();
        extras.putBundle("miui.focus.pics", pics);
        extras.putBundle("miui.focus.actions", actions);
        extras.putString("miui.focus.param", payload(rest, now).toString());
        notification.addExtras(extras);
    }

    static JSONObject payload(RestSnapshot rest, long now) {
        int seconds = (int) Math.max(1, (rest.deadline() - now + 999) / 1000);
        JSONObject timer = Wire.object("timerType", -1, "timerWhen", rest.deadline(), "timerSystemCurrent", now);
        JSONObject mark = Wire.object("type", 1, "pic", MARK);
        JSONObject island = Wire.object("islandProperty", 1, "islandTimeout", seconds, "highlightColor", AMBER,
                "bigIslandArea", Wire.object(
                        "imageTextInfoLeft", Wire.object("type", 1, "picInfo", mark),
                        "sameWidthDigitInfo", Wire.object("timerInfo", timer, "showHighlightColor", true)),
                "smallIslandArea", Wire.object("picInfo", mark));

        // Xiaomi's text, icon and timer-button template is shared by the expanded island and the focus card.
        JSONObject next = Wire.object("type", 2, "title", rest.nextTitle(),
                "content", rest.groupNumber() == 0 ? "组间休息" : "下一组",
                "subContent", rest.nextDetail(), "showDivider", true);
        JSONObject button = Wire.object("type", 2, "content", "组间休息", "timerInfo", timer,
                "colorTitle", "#934300", "colorTitleDark", AMBER,
                "actionInfo", Wire.object("action", SKIP));
        return Wire.object("param_v2", Wire.object("protocol", 1, "business", "workout_rest",
                "islandFirstFloat", false, "enableFloat", false, "updatable", true, "reopen", "reopen",
                "filterWhenNoPermission", false, "timeout", (seconds + 59) / 60, "aodTitle", "组间休息",
                "param_island", island, "baseInfo", next, "picInfo", mark, "hintInfo", button));
    }
}
