package com.strengthvela.training;

import android.app.Activity;
import android.content.pm.PackageManager;
import android.health.connect.*;
import android.health.connect.datatypes.ExerciseSessionRecord;
import android.health.connect.datatypes.ExerciseSessionType;
import android.health.connect.datatypes.Metadata;
import android.health.connect.datatypes.WeightRecord;
import android.os.OutcomeReceiver;
import java.time.Instant;
import java.time.ZoneId;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.function.Consumer;

/** Optional platform Health Connect, no dependency on a service during normal recording. */
final class HealthLink {
    static final int REQUEST=811;
    static void execute(Activity a, Workout record, Consumer<String> status,Runnable refresh){
        if(android.os.Build.VERSION.SDK_INT<34){status.accept("系统版本不支持");return;}
        HealthConnectManager manager=a.getSystemService(HealthConnectManager.class);
        if(manager==null){status.accept("系统未提供健康数据服务");return;}
        String permission=record==null?HealthPermissions.READ_WEIGHT:HealthPermissions.WRITE_EXERCISE;
        if(a.checkSelfPermission(permission)!=PackageManager.PERMISSION_GRANTED){
            a.requestPermissions(new String[]{permission},REQUEST);return;
        }
        if(record==null){
            var range=new TimeInstantRangeFilter.Builder().setStartTime(Instant.now().minus(29,ChronoUnit.DAYS))
                .setEndTime(Instant.now()).build();
            var request=new ReadRecordsRequestUsingFilters.Builder<>(WeightRecord.class)
                .setTimeRangeFilter(range).setAscending(false).setPageSize(1).build();
            manager.readRecords(request,a.getMainExecutor(),new OutcomeReceiver<ReadRecordsResponse<WeightRecord>,HealthConnectException>(){
                @Override public void onError(HealthConnectException e){status.accept("无法读取，请检查授权");}
                @Override public void onResult(ReadRecordsResponse<WeightRecord> r){
                    if(a.isDestroyed())return;
                    if(r.getRecords().isEmpty()){status.accept("最近 29 天没有可读体重");return;}
                    WeightRecord latest=r.getRecords().get(0);
                    String day=latest.getTime().atZone(ZoneId.systemDefault()).toLocalDate().toString();
                    double kg=Math.round(latest.getWeight().getInGrams()/100)/10.0;
                    new android.app.AlertDialog.Builder(a).setTitle("导入体重")
                        .setMessage(day+" · "+kg+" kg。不会覆盖该日已有体重。若已开启同步，该记录也会进入备份。")
                        .setNegativeButton("取消",null).setPositiveButton("导入",(d,i)->{
                            try{
                                if(new PersonalData(a).importWeight(day,kg)){
                                    CloudSync.changed(a);refresh.run();status.accept("已导入体重");
                                }else status.accept("当天已记录体重");
                            }catch(Exception e){status.accept("记录无效，请手动核对");}
                        }).show();
                }
            });
        }else{
            var metadata=new Metadata.Builder().setClientRecordId(Legacy.HEALTH_RECORD_PREFIX+record.session)
                .setClientRecordVersion(Math.max(1,record.rev)).setRecordingMethod(Metadata.RECORDING_METHOD_MANUAL_ENTRY).build();
            var session=new ExerciseSessionRecord.Builder(metadata,Instant.ofEpochMilli(record.startedAt),Instant.ofEpochMilli(record.endedAt),
                ExerciseSessionType.EXERCISE_SESSION_TYPE_STRENGTH_TRAINING).build();
            manager.insertRecords(List.of(session),a.getMainExecutor(),new OutcomeReceiver<InsertRecordsResponse,HealthConnectException>(){
                @Override public void onResult(InsertRecordsResponse ignored){status.accept("已提交到 Health Connect");}
                @Override public void onError(HealthConnectException e){status.accept("未能写入，请检查系统权限和记录时间");}
            });
        }
    }
}
