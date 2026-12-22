package com.laiyingde.training;

import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Handler;
import android.os.SystemClock;

import com.xiaomi.xms.wearable.Wearable;
import com.xiaomi.xms.wearable.auth.Permission;
import com.xiaomi.xms.wearable.message.MessageApi;
import com.xiaomi.xms.wearable.node.Node;
import com.xiaomi.xms.wearable.node.NodeApi;
import com.xiaomi.xms.wearable.service.OnServiceConnectionListener;
import com.xiaomi.xms.wearable.tasks.Task;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.Executor;
import java.util.function.Consumer;

final class XiaomiLink {
    interface Listener {
        void receive(String json);
        void connected();
        void nodeChanged();
        void changed();
        void log(String text);
    }

    private final Context context;
    private final Handler main;
    private final Executor callbacks;
    private final Listener listener;
    private final Runnable poll = this::poll;
    private NodeApi nodes;
    private MessageApi messages;
    private Node node;
    private boolean running;
    private String registeredNode;
    private long registeredTopology;
    private boolean changingListener;
    private boolean companionInstalled;
    private long topology;
    private long query;
    private long queryingSince;
    private long lastReceive;
    private long listenerRegisteredAt;
    private final SilentRepair repair = new SilentRepair();
    private boolean replaceService;
    private boolean replacing;
    private long changingSince;
    private long nextStaleResetAt;
    private boolean serviceWatched;
    private boolean serviceLost;
    private boolean serviceSeen;
    private final OnServiceConnectionListener serviceListener = new OnServiceConnectionListener() {
        @Override public void onServiceConnected() { main.post(XiaomiLink.this::serviceConnected); }
        @Override public void onServiceDisconnected() { main.post(XiaomiLink.this::serviceDisconnected); }
    };
    private String lastError = "";
    private boolean manual;
    private boolean requestedAuth;

    XiaomiLink(Context context, Handler main, Listener listener) {
        this.context = context;
        this.main = main;
        this.callbacks = main::post;
        this.listener = listener;
    }

    void start() {
        if (running) return;
        running = true;
        nodes = Wearable.getNodeApi(context);
        messages = Wearable.getMessageApi(context);
        if (!serviceWatched) {
            serviceWatched = true;
            try {
                Wearable.getServiceApi(context).registerServiceConnectionListener(serviceListener);
            } catch (RuntimeException error) {
                logError("监听小米运动健康服务", error);
            }
        }
        // Coming back from a pause: a listener that has heard nothing may have been dropped by XMS.
        repair.soon();
        refresh();
    }

    /** The app came back on screen: rebuild a listener that has stopped hearing the watch. */
    void foreground() {
        repair.soon();
        refresh();
    }

    /**
     * Pauses node polling only. The node and the XMS listener stay as they are, so a watch event that
     * arrives while the phone UI is in the background is still delivered and acknowledged; tearing the
     * listener down here and re-registering it on resume used to drop watch events in between.
     */
    void stop() {
        running = false;
        main.removeCallbacks(poll);
        query++;
        queryingSince = 0;
    }

    boolean running() { return running; }

    void refresh() {
        if (!running) return;
        main.removeCallbacks(poll);
        poll();
    }

    void beginManual() {
        manual = true;
        requestedAuth = false;
        refresh();
    }

    void endManual() { manual = false; }

    void repairSilentListener() {
        if (manual) repairIfSilent(true);
    }

    /**
     * XMS can drop a registered listener without telling us: the phone can still send, but the watch's
     * hello and taps never arrive. SilentRepair says when to register again and when to replace the connection.
     */
    private void repairIfSilent(boolean now) {
        if (!running || !hasSilentListener() || changingListener || registeredTopology != topology) return;
        SilentRepair.Step step = repair.next(SystemClock.elapsedRealtime(), listenerRegisteredAt, now);
        if (step == SilentRepair.Step.NONE) return;
        replaceService = step == SilentRepair.Step.SERVICE;
        if (replaceService) listener.log("手表应用无回执 · 重新连接小米运动健康服务");
        else if (repair.attempts() == 1) listener.log("手表应用无回执 · 重建 XMS 消息监听");
        if (repair.attempts() == 3) {
            listener.log("重建监听后仍收不到手表消息 · 请确认手表上已打开来硬的；仍不行时强行停止小米运动健康再打开，来硬的会自动重新注册");
        }
        removeListener();
    }

    /**
     * Drops the binding to 小米运动健康 and binds again, as a restart of this app would. The SDK has no call for
     * it and keeps one connection per process, so this resets its client. serviceConnected() then registers the
     * listener; if the service does not come back, the next poll makes the SDK bind once more.
     */
    private void replaceService() {
        replaceService = false;
        com.xiaomi.xms.wearable.d client = messages.apiClient;
        serviceSeen = true;
        serviceLost = false;
        replacing = true;
        query++;
        queryingSince = 0;
        busy();
        try {
            client.c.unbindService(client.i);
        } catch (IllegalArgumentException notBound) { /* Already unbound: bind again below. */ }
        client.f = null;
        client.d = false;
        forgetSdkListener();
        try {
            client.a();
        } catch (RuntimeException error) {
            changingListener = false;
            logError("重新连接小米运动健康", error);
        }
    }

    /**
     * The XMS SDK keeps one message listener per process in its client and forgets it only when the
     * service confirms a removal. When 小米运动健康 restarts, the new service has no callback for us, yet
     * the SDK still holds the old one: removal fails on the service side and adding fails locally with
     * "you have registered", until our process dies. Clearing that record lets us register again.
     */
    private void forgetSdkListener() {
        if (messages != null) messages.apiClient.l = null;
    }

    private void serviceDisconnected() {
        if (serviceLost) return;
        serviceLost = true;
        listener.log("小米运动健康服务断开 · 重连后自动重新注册监听");
        forgetSdkListener();
        registeredNode = null;
        // Calls queued in the SDK are dropped on disconnect, so their callbacks never arrive.
        changingListener = false;
        replaceService = false;
        query++;
        queryingSince = 0;
        listener.changed();
    }

    /**
     * The first call is the initial bind (or the SDK reporting an existing one). Any later call is a new
     * service instance. Force-stopping 小米运动健康 reaches the SDK as onBindingDied, which rebinds without
     * telling its listeners about the disconnect, so do not wait for serviceDisconnected first.
     */
    private void serviceConnected() {
        if (!serviceSeen) {
            serviceSeen = true;
            serviceLost = false;
            return;
        }
        boolean announced = serviceLost;
        serviceLost = false;
        listener.log(announced || replacing ? "小米运动健康服务已重连 · 重新注册监听" : "小米运动健康服务已重启 · 重新注册监听");
        if (!replacing) repair.soon();
        replacing = false;
        replaceService = false;
        forgetSdkListener();
        registeredNode = null;
        changingListener = false;
        query++;
        queryingSince = 0;
        refresh();
    }

    private void busy() {
        changingListener = true;
        changingSince = SystemClock.elapsedRealtime();
    }

    private void poll() {
        companionInstalled = hasPackage("com.mi.health") || hasPackage("com.xiaomi.wearable");
        if (!companionInstalled) {
            changeNode(null);
            listener.changed();
            main.postDelayed(poll, 4_000);
            return;
        }
        long now = SystemClock.elapsedRealtime();
        if (changingListener && now - changingSince >= 15_000) {
            changingListener = false;
            listener.log("小米 SDK 未回应监听操作 · 重试");
            // A service that does not even answer the removal is replaced without it.
            if (replaceService) {
                registeredNode = null;
                replaceService();
            }
        }
        if (queryingSince == 0 || now - queryingSince >= 8_000) {
            queryingSince = now;
            long request = ++query;
            call(() -> nodes.getConnectedNodes(), found -> {
                if (!running || request != query) return;
                queryingSince = 0;
                changeNode(preferred(found));
                ensureListening();
                repairIfSilent(false);
            }, error -> {
                if (!running || request != query) return;
                queryingSince = 0;
                changeNode(null);
                logError("查询节点", error);
            });
        }
        listener.changed();
        main.postDelayed(poll, 4_000);
    }

    private boolean hasPackage(String name) {
        try {
            return context.getPackageManager().getApplicationInfo(name, 0).enabled;
        } catch (PackageManager.NameNotFoundException ignored) {
            return false;
        }
    }

    private Node preferred(List<Node> candidates) {
        if (candidates == null || candidates.isEmpty()) return null;
        for (Node candidate : candidates) {
            if (node != null && node.id.equals(candidate.id)) return candidate;
        }
        for (Node candidate : candidates) {
            if (candidate.name != null && candidate.name.toLowerCase(Locale.ROOT).contains("watch s4")) {
                return candidate;
            }
        }
        return candidates.get(0);
    }

    private void changeNode(Node next) {
        if (node == null && next == null) return;
        if (node != null && next != null && node.id.equals(next.id)) return;
        node = next;
        topology++;
        lastReceive = 0;
        lastError = "";
        listener.nodeChanged();
        listener.log(next == null ? "手表节点断开" : "发现节点 · " + next.name);
    }

    private void ensureListening() {
        if (!running || node == null || changingListener) return;
        if (registeredNode == null) {
            register(node.id);
        } else if (!hasListener() || registeredTopology != topology) {
            // XMS keeps one listener per process. Remove it only after a node is available again.
            removeListener();
        }
    }

    private void removeListener() {
        String previous = registeredNode;
        busy();
        call(() -> messages.removeListener(previous), ignored -> listenerRemoved(), error -> {
            if (error instanceof IllegalStateException && "you have not registered".equals(error.getMessage())) {
                listenerRemoved();
                return;
            }
            // The service no longer knows our listener (it restarted): drop the SDK's stale record too.
            logError("移除监听", error);
            forgetSdkListener();
            listenerRemoved();
        });
    }

    private void listenerRemoved() {
        changingListener = false;
        registeredNode = null;
        if (replaceService) replaceService();
        else ensureListening();
    }

    private void register(String target) {
        busy();
        call(() -> messages.addListener(target, (sender, bytes) -> {
            if (bytes == null || bytes.length > Wire.MAX_BYTES) return;
            String json = new String(bytes, StandardCharsets.UTF_8);
            main.post(() -> {
                if (node != null && node.id.equals(target) && target.equals(sender)) {
                    listener.receive(json);
                }
            });
        }), ignored -> {
            changingListener = false;
            registeredNode = target;
            registeredTopology = topology;
            listenerRegisteredAt = SystemClock.elapsedRealtime();
            lastError = "";
            if (running && hasListener()) {
                listener.log("XMS 消息监听已注册");
                listener.connected();
            } else {
                ensureListening();
            }
        }, error -> {
            changingListener = false;
            long at = SystemClock.elapsedRealtime();
            if (error instanceof IllegalStateException && "you have registered".equals(error.getMessage())
                    && at >= nextStaleResetAt && running && node != null && node.id.equals(target)) {
                // The SDK still holds a listener the service may have lost: remove it, then register again.
                nextStaleResetAt = at + 10_000;
                listener.log("小米 SDK 残留旧监听 · 清除后重新注册");
                registeredNode = target;
                removeListener();
                return;
            }
            logError("注册监听", error);
            if (running && manual && !requestedAuth && node != null && node.id.equals(target)
                    && "PermissionDeniedException".equals(error.getClass().getSimpleName())) {
                requestedAuth = true;
                requestPermission();
            }
        });
    }

    private boolean hasListener() { return node != null && node.id.equals(registeredNode); }

    void received() {
        boolean first = !watchResponding();
        lastReceive = SystemClock.elapsedRealtime();
        repair.heard();
        if (first) listener.log("收到手表应用消息");
    }

    boolean watchResponding() {
        return lastReceive != 0 && SystemClock.elapsedRealtime() - lastReceive < 16_000;
    }

    boolean hasNode() { return node != null; }
    boolean hasSilentListener() { return hasListener() && !watchResponding(); }

    String status() {
        if (!running && !hasListener()) return "同步已暂停";
        if (!companionInstalled) return "未检测到小米运动健康";
        if (node == null) return "等待已配对手表";
        if (watchResponding()) return "手表应用在线 · " + node.name;
        if (hasListener()) return "手表节点在线 · 等待应用回应";
        return "手表节点在线 · 等待消息通道";
    }

    void send(List<String> packets) {
        if (!hasListener()) return;
        sendPacket(packets, 0, node.id, topology);
    }

    private void sendPacket(List<String> packets, int index, String target, long generation) {
        if (index >= packets.size() || generation != topology || !hasListener()) return;
        byte[] bytes = packets.get(index).getBytes(StandardCharsets.UTF_8);
        if (bytes.length > Wire.MAX_BYTES) {
            listener.log("发送已取消 · 消息超过 1024 字节");
            return;
        }
        call(() -> messages.sendMessage(target, bytes), ignored -> sendPacket(packets, index + 1, target, generation), error -> {
            if (generation == topology) logError("发送", error);
        });
    }

    void openWatch() {
        if (node == null) {
            listener.log("未发现手表节点，请在手表手动打开");
            refresh();
            return;
        }
        String target = node.id;
        long generation = topology;
        call(() -> nodes.isWearAppInstalled(target), installed -> {
            if (generation != topology) return;
            if (!Boolean.TRUE.equals(installed)) {
                listener.log("小米 SDK 报告手表端未安装");
                return;
            }
            launch(target, generation);
        }, error -> {
            if (generation != topology) return;
            logError("查询手表应用", error);
            launch(target, generation);
        });
    }

    private void launch(String target, long generation) {
        call(() -> nodes.launchWearApp(target, "pages/index"), ignored -> {
            if (generation == topology) listener.log("唤起调用成功 · 等待手表页面回执");
        }, error -> {
            if (generation == topology) logError("唤起手表", error);
        });
    }

    void requestPermission() {
        if (node == null) {
            listener.log("授权需要已连接的手表节点");
            return;
        }
        String target = node.id;
        call(() -> Wearable.getAuthApi(context).requestPermission(target, Permission.DEVICE_MANAGER),
                granted -> {
                    listener.log("小米 SDK 授权返回 · " + (granted == null ? 0 : granted.length) + " 项");
                    refresh();
                }, error -> logError("小米 SDK 授权", error));
    }

    private void logError(String operation, Exception error) {
        String report = operation + " · " + error.getClass().getSimpleName()
                + (error.getMessage() == null ? "" : " · " + error.getMessage());
        if (report.equals(lastError)) return;
        lastError = report;
        listener.log(report);
    }

    private <T> void call(java.util.function.Supplier<Task<T>> task, Consumer<T> success,
                          Consumer<Exception> failed) {
        try {
            task.get().addOnSuccessListener(callbacks, success::accept)
                    .addOnFailureListener(callbacks, failed::accept);
        } catch (RuntimeException error) {
            main.post(() -> failed.accept(error));
        }
    }
}
