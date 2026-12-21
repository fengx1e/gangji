package com.strengthvela.training;

import android.bluetooth.BluetoothDevice;
import android.content.Context;
import android.os.Handler;
import android.os.SystemClock;
import com.strengthvela.testlink.Peer;
import java.util.List;

// Substituted only in the lab-generated Training.java. Never registers an XMS listener.
final class LabLink {
    interface Listener {
        void receive(String json);
        void connected();
        void nodeChanged();
        void changed();
        void log(String text);
    }
    private final Context context;
    private final Handler main;
    private final Listener observer;
    private BluetoothDevice watch;
    private Peer peer;
    private boolean running;
    private long received;
    private final Runnable reconnect=this::refresh;
    LabLink(Context context,Handler main,Listener observer) {
        this.context=context;
        this.main=main;
        this.observer=observer;
    }
    void select(BluetoothDevice d) {
        stop(); watch=d;
        start();
    }
    void start() {running=true;refresh();}
    void foreground() {refresh();}
    void stop() {
        running=false;
        main.removeCallbacks(reconnect);
        if(peer!=null) peer.close();
        peer=null;
        received=0;
        observer.nodeChanged();
    }
    boolean running(){return running;}
    boolean hasNode(){return peer!=null && peer.ready();}
    void refresh(){
        if(!running || peer!=null || watch==null) return;
        main.removeCallbacks(reconnect);
        Peer attempt=new Peer();
        peer=attempt;
        attempt.open(context,watch,false,new Peer.Events(){
            public void connected(){if(peer==attempt) observer.connected();}
            public void packet(String s){if(peer==attempt) observer.receive(s);}
            public void disconnected(){
                if(peer!=attempt)return;
                peer=null;
                received=0;
                observer.nodeChanged();
                observer.changed();
                if(running) main.postDelayed(reconnect,5000);
            }
        });
    }
    void send(List<String> batch){if(hasNode()) peer.send(batch);}
    void received(){received=SystemClock.elapsedRealtime();}
    boolean watchResponding(){return received>0 && SystemClock.elapsedRealtime()-received<16000;}
    boolean hasSilentListener(){return hasNode()&&!watchResponding();}
    String status(){return watch==null?"未选测试手表":hasNode()?"蓝牙已连接":"等待测试手表";}
    void beginManual(){refresh();}
    void endManual(){}
    void repairSilentListener(){refresh();}
    void openWatch(){observer.log("请在表端手动打开来硬的腕上");}
    void requestPermission(){observer.log("从来硬的联调入口选择已配对手表");}
}
