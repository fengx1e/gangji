package com.strengthvela.training;

import android.bluetooth.BluetoothDevice;
import android.content.Context;
import android.os.Handler;
import android.os.SystemClock;

import com.strengthvela.testlink.Peer;
import org.json.JSONException;
import org.json.JSONObject;
import java.util.List;

/** Main thread only. XMS stays the default. The RFCOMM selection lives only in this process.
 * Callbacks from a previous transport must never edit a workout on the newly selected one. */
final class WatchLink implements XiaomiLink.Listener {
    private final XiaomiLink xms;
    private final Context context;
    private final Handler main;
    private final XiaomiLink.Listener observer;
    private final Runnable retry = this::refresh;
    private BluetoothDevice selected;
    private Peer socket;
    private boolean running;
    private boolean greeted;
    private long lastPacket;

    WatchLink(Context context, Handler main, XiaomiLink.Listener observer) {
        this.context = context;
        this.main = main;
        this.observer = observer;
        xms = new XiaomiLink(context, main, this);
    }

    boolean androidMode() { return selected != null; }

    void select(BluetoothDevice device) {
        boolean resume = running;
        stop();
        selected = device;
        observer.nodeChanged();
        if (resume) start();
        observer.changed();
    }

    void start() {
        if (running) return;
        running = true;
        if (androidMode()) refresh(); else xms.start();
    }
    void stop() {
        running = false;
        main.removeCallbacks(retry);
        if (!androidMode()) xms.stop();
        if (socket != null) socket.close();
        socket = null;
        greeted = false;
        lastPacket = 0;
    }
    boolean running() { return running; }
    void foreground() { if (androidMode()) refresh(); else xms.foreground(); }

    void refresh() {
        if (!androidMode()) { xms.refresh(); return; }
        if (!running || socket != null) return;
        main.removeCallbacks(retry);
        Peer attempt = new Peer();
        socket = attempt;
        attempt.open(context, selected, false, new Peer.Events() {
            public void connected() {
                if (socket == attempt) observer.changed();
            }
            public void packet(String raw) {
                if (socket != attempt) return;
                try {
                    JSONObject frame = new JSONObject(raw);
                    if (Wire.integer(frame,"v",-1) != Wire.VERSION) return;
                    String type = frame.optString("type");
                    if (!"hello".equals(type) && !(greeted && "event".equals(type))) return;
                    // First hello triggers Training.publish. Never broadcast before it arrives.
                    greeted = true;
                    observer.receive(raw);
                } catch (JSONException ignored) { /* Invalid frames do not change the session. */ }
            }
            public void disconnected() {
                if (socket != attempt) return;
                socket = null;
                lastPacket = 0;
                greeted = false;
                observer.nodeChanged();
                observer.changed();
                if (running) main.postDelayed(retry, 5000);
            }
        });
    }

    void send(List<String> packets) {
        if (!androidMode()) xms.send(packets);
        else if (hasNode()) socket.send(packets);
    }
    boolean hasNode() {
        return androidMode() ? greeted && socket != null && socket.ready() : xms.hasNode();
    }
    void received() {
        if (androidMode()) lastPacket = SystemClock.elapsedRealtime(); else xms.received();
    }
    boolean watchResponding() {
        return androidMode() ? hasNode() && lastPacket > 0 && SystemClock.elapsedRealtime()-lastPacket < 16000
            : xms.watchResponding();
    }
    boolean hasSilentListener() { return !androidMode() && xms.hasSilentListener(); }
    String status() {
        if (!androidMode()) return xms.status();
        return watchResponding() ? "安卓表已连接" : "等待安卓表 · 请在表端连接手机";
    }
    void beginManual() { if (androidMode()) refresh(); else xms.beginManual(); }
    void endManual() { if (!androidMode()) xms.endManual(); }
    void repairSilentListener() { if (androidMode()) refresh(); else xms.repairSilentListener(); }
    void openWatch() {
        if (androidMode()) observer.log("请在安卓表打开来硬的腕上并连接手机"); else xms.openWatch();
    }
    void requestPermission() {
        if (androidMode()) observer.log("如需恢复小米连接，请在关于页切回小米手表"); else xms.requestPermission();
    }

    // XiaomiLink retains its SDK listener even when polling is paused.
    @Override public void receive(String json) { if (!androidMode()) observer.receive(json); }
    @Override public void connected() { if (!androidMode()) observer.connected(); }
    @Override public void nodeChanged() { if (!androidMode()) observer.nodeChanged(); }
    @Override public void changed() { if (!androidMode()) observer.changed(); }
    @Override public void log(String text) { if (!androidMode()) observer.log(text); }
}
