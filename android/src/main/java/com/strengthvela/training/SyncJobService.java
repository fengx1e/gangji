package com.strengthvela.training;

import android.app.job.JobParameters;
import android.app.job.JobService;
import android.os.Handler;
import android.os.Looper;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;

/** Uploads one backup snapshot when the network is available; see CloudSync and docs/cloud-sync.md. */
public final class SyncJobService extends JobService {
    private final Handler main = new Handler(Looper.getMainLooper());
    private volatile Thread worker;

    @Override public boolean onStartJob(JobParameters params) {
        CloudSync sync = new CloudSync(this);
        if (!sync.enabled()) return false;
        Training training = Training.get(this);
        CloudSync.Credentials auth;
        try {
            auth = sync.credentials();
        } catch (GeneralSecurityException | RuntimeException unreadable) {
            sync.recordFailure("无法读取网关令牌或上传密钥，请重新填写", System.currentTimeMillis());
            training.log("同步到 ChatGPT · 失败 · 无法读取凭证");
            refresh(training);
            return false;
        }
        // Read the database on the main thread, where every other writer runs.
        long snapshotAt = System.currentTimeMillis();
        JSONObject backup = Backup.build(Backup.appInfo(this), training.store.templates(), training.store.history(),
                new PersonalData(this).backup(), snapshotAt);
        JSONArray history = backup.optJSONArray("history");
        int workouts = history == null ? 0 : history.length();
        Thread[] self = new Thread[1];
        Thread thread = new Thread(() -> {
            CloudSync.Result result;
            try {
                byte[] raw = CloudSync.payload(backup).toString().getBytes(StandardCharsets.UTF_8);
                byte[] body = raw.length > CloudSync.MAX_UNCOMPRESSED ? null : CloudSync.gzip(raw);
                result = body == null || body.length > CloudSync.MAX_COMPRESSED
                        ? new CloudSync.Result(CloudSync.Outcome.FAIL, "数据超过上传大小上限", 0, new JSONObject())
                        : sync.upload(body, snapshotAt, auth);
            } catch (IOException | JSONException | RuntimeException error) {
                result = new CloudSync.Result(CloudSync.Outcome.FAIL, "整理上传数据失败", 0, new JSONObject());
            }
            if (Thread.currentThread().isInterrupted()) return;
            CloudSync.Result done = result;
            main.post(() -> {
                if (worker == self[0]) finish(params, sync, training, done, snapshotAt, workouts);
            });
        }, "cloud-sync");
        self[0] = thread;
        worker = thread;
        thread.start();
        return true;
    }

    private void finish(JobParameters params, CloudSync sync, Training training, CloudSync.Result result, long snapshotAt, int workouts) {
        long now = System.currentTimeMillis();
        if (result.outcome() == CloudSync.Outcome.OK) {
            sync.recordSuccess(snapshotAt, workouts, now);
            training.log("同步到 ChatGPT · 成功 · " + workouts + " 次训练" + (result.code() == 409 ? " · 服务器已有更新数据" : ""));
        } else {
            sync.recordFailure(result.message(), now);
            training.log("同步到 ChatGPT · " + (result.outcome() == CloudSync.Outcome.RETRY ? "稍后重试" : "失败")
                    + (result.code() == 0 ? "" : " · HTTP " + result.code()));
        }
        refresh(training);
        worker = null;
        jobFinished(params, result.outcome() == CloudSync.Outcome.RETRY);
    }

    /** Lets an open page show the new sync status. */
    private static void refresh(Training training) {
        if (training.observer != null) training.observer.run();
    }

    @Override public boolean onStopJob(JobParameters params) {
        Thread thread = worker;
        worker = null;
        if (thread != null) thread.interrupt();
        return true;
    }
}
