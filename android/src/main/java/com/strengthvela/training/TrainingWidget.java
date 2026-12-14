package com.strengthvela.training;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;
import org.json.JSONArray;
import org.json.JSONObject;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.DayOfWeek;
import java.time.temporal.TemporalAdjusters;

/** Read-only home widget. Opening the app never creates an extra workout. */
public final class TrainingWidget extends AppWidgetProvider {
    @Override public void onUpdate(Context context,AppWidgetManager manager,int[] ids){
        try(WorkoutStore store=new WorkoutStore(context)){
            update(context,store,store.load());
        }
    }
    static void update(Context context, WorkoutStore store, Workout w) {
        try {
            AppWidgetManager manager=AppWidgetManager.getInstance(context);
            ComponentName name=new ComponentName(context,TrainingWidget.class);
            if(manager==null||manager.getAppWidgetIds(name).length==0)return;
            LocalDate now=LocalDate.now();
            long monday=now.with(TemporalAdjusters.previousOrSame(DayOfWeek.MONDAY)).atStartOfDay(ZoneId.systemDefault()).toInstant().toEpochMilli();
            JSONObject schedule=new PersonalData(context).tools().optJSONObject("schedule");
            int count=0;
            JSONArray order=schedule==null?null:schedule.optJSONArray("order");
            boolean rotating=order!=null&&order.length()>0&&"rotate".equals(schedule.optString("method"));
            int pos=0;
            boolean done=false;
            long id=0;
            if(schedule!=null&&!rotating){
                JSONArray week=schedule.optJSONArray("week");
                id=week==null?0:week.optLong(now.getDayOfWeek().getValue()%7);
                JSONObject ex=schedule.optJSONObject("exceptions");
                if(ex!=null)id=ex.optLong(now.toString(),id);
            }
            java.util.List<Workout> history=store.history();
            for(int i=history.size()-1;i>=0;i--){
                Workout h=history.get(i);
                if(h.startedAt>=monday)count++;
                if(schedule==null||h.endedAt<schedule.optLong("since"))continue;
                if(rotating && order.optLong(pos)==h.templateId)pos=(pos+1)%order.length();
                if(h.templateId==id && h.startedAt>=now.atStartOfDay(ZoneId.systemDefault()).toInstant().toEpochMilli())done=true;
            }
            if(rotating&&schedule.optString("defer").compareTo(now.toString())<=0)id=order.optLong(pos);
            String action="查看训练计划 ›";
            if(w.active())action="继续训练 ›";
            else if(id>0&&(!done||rotating)){
                JSONArray plans=store.templates();
                for(int i=0;i<plans.length();i++){
                    JSONObject p=plans.optJSONObject(i);
                    if(p.optLong("id")==id)action="下一练 · "+p.optString("name");
                }
            }
            RemoteViews view=new RemoteViews(context.getPackageName(),R.layout.training_widget);
            view.setTextViewText(R.id.widget_count,"杠迹  ·  本周 "+count+" 次");
            view.setTextViewText(R.id.widget_action,action);
            Intent open=new Intent(context,MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP|Intent.FLAG_ACTIVITY_CLEAR_TOP)
                .putExtra(WorkoutNotification.OPEN_WORKOUT,w.active());
            view.setOnClickPendingIntent(R.id.widget_body,PendingIntent.getActivity(context,72,open,
                PendingIntent.FLAG_UPDATE_CURRENT|PendingIntent.FLAG_IMMUTABLE));
            manager.updateAppWidget(name,view);
        }catch(RuntimeException ignored){ android.util.Log.w("Gangji","无法刷新训练小组件"); }
    }
}
