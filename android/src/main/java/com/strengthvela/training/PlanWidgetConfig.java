package com.strengthvela.training;

import android.app.Activity;
import android.app.AlertDialog;
import android.appwidget.AppWidgetManager;
import android.content.Intent;
import android.os.Bundle;
import org.json.JSONArray;
import org.json.JSONObject;
import java.util.List;

/** Picks the plan a PlanWidget starts. Opened by the launcher when the widget is added, or by tapping a stale one. */
public final class PlanWidgetConfig extends Activity {
    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        int widget = getIntent().getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID);
        setResult(RESULT_CANCELED, new Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, widget));
        if (widget == AppWidgetManager.INVALID_APPWIDGET_ID) { finish(); return; }
        Lang lang = Lang.of(this);
        JSONArray templates;
        try (WorkoutStore store = new WorkoutStore(this)) { templates = store.templates(); }
        List<JSONObject> plans = Templates.sorted(templates);
        AlertDialog.Builder dialog = new AlertDialog.Builder(this).setTitle(lang.t("选择小组件要开练的计划"))
                .setOnCancelListener(d -> finish());
        if (plans.isEmpty()) {
            dialog.setMessage(lang.t("还没有计划。先在来硬的里新建或导入一个计划，再添加这个小组件。"))
                    .setPositiveButton(lang.t("知道了"), (d, w) -> finish());
        } else {
            String[] names = new String[plans.size()];
            for (int i = 0; i < names.length; i++) names[i] = plans.get(i).optString("name");
            dialog.setItems(names, (d, which) -> {
                PlanWidget.choose(this, widget, plans.get(which).optLong("id"));
                PlanWidget.update(this, AppWidgetManager.getInstance(this), new int[]{widget}, templates);
                setResult(RESULT_OK, new Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, widget));
                finish();
            });
        }
        dialog.show();
    }
}
