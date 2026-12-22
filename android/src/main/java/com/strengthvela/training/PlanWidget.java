package com.strengthvela.training;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.widget.RemoteViews;
import org.json.JSONArray;
import org.json.JSONObject;

/**
 * A home widget for one plan the user picked (PlanWidgetConfig). A tap opens the app and starts that plan through
 * the page, so the equipment check, this week of a cycle and % of 1RM apply as they do on the phone.
 */
public final class PlanWidget extends AppWidgetProvider {
    static final String START_PLAN = "startPlan";
    private static final String PREFS = "planWidgets";

    static void choose(Context context, int widget, long plan) {
        prefs(context).edit().putLong("w" + widget, plan).apply();
    }

    private static SharedPreferences prefs(Context context) { return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE); }

    @Override public void onUpdate(Context context, AppWidgetManager manager, int[] ids) {
        try (WorkoutStore store = new WorkoutStore(context)) { update(context, manager, ids, store.templates()); }
    }

    @Override public void onDeleted(Context context, int[] ids) {
        SharedPreferences.Editor edit = prefs(context).edit();
        for (int id : ids) edit.remove("w" + id);
        edit.apply();
    }

    /** Called whenever plans may have changed: renamed or deleted plans show at once. */
    static void updateAll(Context context, JSONArray templates) {
        try {
            AppWidgetManager manager = AppWidgetManager.getInstance(context);
            if (manager == null) return;
            int[] ids = manager.getAppWidgetIds(new ComponentName(context, PlanWidget.class));
            if (ids.length > 0) update(context, manager, ids, templates);
        } catch (RuntimeException ignored) { android.util.Log.w("LaiYingDe", "无法刷新计划小组件"); }
    }

    static void update(Context context, AppWidgetManager manager, int[] ids, JSONArray templates) {
        Lang lang = Lang.of(context);
        for (int id : ids) {
            long planId = prefs(context).getLong("w" + id, 0);
            JSONObject plan = find(templates, planId);
            RemoteViews view = new RemoteViews(context.getPackageName(), R.layout.plan_widget);
            Intent open = new Intent(context, plan == null ? PlanWidgetConfig.class : MainActivity.class)
                    .setData(Uri.parse("laiyingde://plan-widget/" + id))
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
            if (plan == null) {
                open.putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id);
                view.setTextViewText(R.id.plan_widget_name, lang.t("计划已删除"));
                view.setTextViewText(R.id.plan_widget_action, lang.t("点按重新选择 ›"));
            } else {
                open.putExtra(START_PLAN, planId);
                JSONArray moves = plan.optJSONArray("moves");
                int sets = 0;
                for (int i = 0; moves != null && i < moves.length(); i++) {
                    JSONArray rows = moves.optJSONObject(i).optJSONArray("sets");
                    sets += rows == null ? 0 : rows.length();
                }
                view.setTextViewText(R.id.plan_widget_name, plan.optString("name"));
                view.setTextViewText(R.id.plan_widget_action, lang.t((moves == null ? 0 : moves.length()) + " 个动作 · " + sets + " 组 · 开练 ›"));
            }
            view.setOnClickPendingIntent(R.id.plan_widget_body, PendingIntent.getActivity(context, 9000 + id, open,
                    PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
            manager.updateAppWidget(id, view);
        }
    }

    private static JSONObject find(JSONArray templates, long id) {
        for (int i = 0; id > 0 && i < templates.length(); i++) {
            JSONObject p = templates.optJSONObject(i);
            if (p != null && p.optLong("id") == id) return p;
        }
        return null;
    }
}
