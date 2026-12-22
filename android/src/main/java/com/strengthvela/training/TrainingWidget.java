package com.strengthvela.training;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;
import java.time.LocalDate;
import java.time.ZoneId;

/** Read-only home widget. Opening the app never creates an extra workout. */
public final class TrainingWidget extends AppWidgetProvider {
    @Override public void onUpdate(Context context,AppWidgetManager manager,int[] ids){
        try(WorkoutStore store=new WorkoutStore(context)){
            update(context,store,store.load());
        }
    }
    static void update(Context context, WorkoutStore store, Workout w) {
        try {
            PlanWidget.updateAll(context,store.templates());
            AppWidgetManager manager=AppWidgetManager.getInstance(context);
            ComponentName name=new ComponentName(context,TrainingWidget.class);
            if(manager==null||manager.getAppWidgetIds(name).length==0)return;
            Lang lang=Lang.of(context);
            WidgetSummary summary = WidgetSummary.read(LocalDate.now(), ZoneId.systemDefault(),
                    new PersonalData(context).tools().optJSONObject("schedule"), store.templates(), store.history());
            String action = w.active() ? lang.t("继续训练 ›")
                    : summary.next() == null ? lang.t("查看计划")
                    : lang.t("下一练 · ") + summary.next();
            RemoteViews view=new RemoteViews(context.getPackageName(),R.layout.training_widget);
            view.setTextViewText(R.id.widget_count,lang.t("来硬的 · 本周 "+summary.count()+" 次"));
            view.setTextViewText(R.id.widget_action,action);
            Intent open=new Intent(context,MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP|Intent.FLAG_ACTIVITY_CLEAR_TOP)
                .putExtra(WorkoutNotification.OPEN_WORKOUT,w.active());
            view.setOnClickPendingIntent(R.id.widget_body,PendingIntent.getActivity(context,72,open,
                PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE));
            manager.updateAppWidget(name,view);
        }catch(RuntimeException ignored){ android.util.Log.w("LaiYingDe","无法刷新训练小组件"); }
    }
}
