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
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.FutureTask;

/**
 * One sync pass when the network is available (see CloudSync and docs/cloud-sync.md): apply the changes ChatGPT
 * queued, report what happened to them, then upload a fresh snapshot if anything changed.
 */
public final class SyncJobService extends JobService {
    private final Handler main = new Handler(Looper.getMainLooper());
    private volatile Thread worker;

    @Override public boolean onStartJob(JobParameters params) {
        CloudSync sync = new CloudSync(this);
        if (!sync.enabled()) return false;
        if (params.getJobId() == CloudSync.PULL_JOB_ID) {
            // The periodic job only queues a pass, so two passes never run at once.
            CloudSync.pullSoon(this);
            return false;
        }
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
        PersonalData personal = new PersonalData(this);
        GptChanges changes = new GptChanges(this);
        Thread[] self = new Thread[1];
        Thread thread = new Thread(() -> {
            try {
                pass(params, sync, training, personal, changes, auth, self[0]);
            } catch (InterruptedException stopped) {
                Thread.currentThread().interrupt();
            }
        }, "cloud-sync");
        self[0] = thread;
        worker = thread;
        thread.start();
        return true;
    }

    private void pass(JobParameters params, CloudSync sync, Training training, PersonalData personal, GptChanges changes,
                      CloudSync.Credentials auth, Thread self) throws InterruptedException {
        // 1. ChatGPT changes. The stores are only touched on the main thread, where every other writer runs.
        CloudSync.Result pulled = sync.changes(auth);
        JSONArray queued = pulled.outcome() == CloudSync.Outcome.OK ? pulled.body().optJSONArray("changes") : null;
        if (queued != null && queued.length() > 0) onMain(() -> {
            int count = changes.applyAll(GptChanges.local(training.store, personal, this), queued, System.currentTimeMillis());
            if (count > 0) sync.markDirty(System.currentTimeMillis());
            training.log("ChatGPT 改动 · 收到 " + queued.length() + " 条 · 写入 " + count + " 条");
            refresh(training);
            return null;
        });
        // A 404 is a plugin without ChatGPT writes; anything else that fails is worth showing.
        if (pulled.outcome() == CloudSync.Outcome.FAIL && pulled.code() != 404) onMain(() -> {
            sync.recordFailure(pulled.message(), System.currentTimeMillis());
            refresh(training);
            return null;
        });
        JSONArray reports = onMain(changes::reports);
        if (reports.length() > 0 && sync.report(reports, auth).outcome() == CloudSync.Outcome.OK) onMain(() -> {
            changes.reported(reports);
            return null;
        });

        // 2. The snapshot, when something changed since the last upload.
        long snapshotAt = System.currentTimeMillis();
        JSONObject backup = onMain(() -> sync.pending() ? Backup.build(Backup.appInfo(this), training.store.templates(),
                training.store.history(), CloudTraining.backup(personal, sync.shareTraining()), snapshotAt) : null);
        if (backup == null) {
            main.post(() -> {
                if (worker != self) return;
                worker = null;
                jobFinished(params, false);
            });
            return;
        }
        JSONArray history = backup.optJSONArray("history");
        int workouts = history == null ? 0 : history.length();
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
            if (worker == self) finish(params, sync, training, done, snapshotAt, workouts);
        });
    }

    /** Runs {@code task} on the main thread and waits for it. */
    private <T> T onMain(Callable<T> task) throws InterruptedException {
        FutureTask<T> future = new FutureTask<>(task);
        main.post(future);
        try {
            return future.get();
        } catch (ExecutionException failed) {
            Throwable cause = failed.getCause();
            if (cause instanceof RuntimeException runtime) throw runtime;
            throw new IllegalStateException(cause);
        }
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
        if (training.observer != null) training.observer.update(true);
    }

    @Override public boolean onStopJob(JobParameters params) {
        Thread thread = worker;
        worker = null;
        if (thread != null) thread.interrupt();
        return true;
    }
}
