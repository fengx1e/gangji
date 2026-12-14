package com.strengthvela.testlink;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothManager;
import android.bluetooth.BluetoothServerSocket;
import android.bluetooth.BluetoothSocket;
import android.content.Context;
import android.content.pm.PackageManager;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.widget.Toast;

import java.io.Closeable;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.function.Consumer;

/** Lab only: authenticated RFCOMM, manually selected already-bonded peers.
 * Neither end scans, pairs, changes a bond or falls back to an insecure socket.
 * Pairing authenticates the device, not the other application. Use synthetic data. */
public final class Peer {
    private static final UUID SERVICE = UUID.fromString("25415a22-878d-4dbd-8e1c-e0a8aafcdc71");
    private final Handler main = new Handler(Looper.getMainLooper());
    private final ArrayBlockingQueue<List<String>> queue = new ArrayBlockingQueue<>(12);
    private volatile boolean closed;
    private volatile boolean ready;
    private volatile BluetoothSocket socket;
    private volatile BluetoothServerSocket listener;

    public interface Events {
        void packet(String raw);
        void connected();
        void disconnected();
    }

    public static void choose(Activity context, Consumer<BluetoothDevice> selected, Runnable cancel) {
        if (Build.VERSION.SDK_INT >= 31 &&
            context.checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT) != PackageManager.PERMISSION_GRANTED) {
            context.requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT}, 61);
            return;
        }
        BluetoothManager manager = context.getSystemService(BluetoothManager.class);
        BluetoothAdapter adapter = manager == null ? null : manager.getAdapter();
        try {
            if (adapter != null && adapter.isEnabled() && !adapter.getBondedDevices().isEmpty()) {
                List<BluetoothDevice> devices = new ArrayList<>(adapter.getBondedDevices());
                String[] names = new String[devices.size()];
                for (int i=0; i<names.length; i++) {
                    BluetoothDevice d=devices.get(i);
                    names[i]=d.getName()+" · "+d.getAddress().substring(12);
                }
                new AlertDialog.Builder(context).setTitle("仅用模拟数据 · 选择已配对设备")
                    .setItems(names, (dialog,i)->selected.accept(devices.get(i)))
                    .setNegativeButton("取消",(dialog,i)->cancel.run()).setOnCancelListener(d->cancel.run()).show();
                return;
            }
        } catch (SecurityException ignored) { }
        Toast.makeText(context,"无可用已配对蓝牙设备，请勿解除原配对",Toast.LENGTH_LONG).show();
        cancel.run();
    }

    public void open(Context context, BluetoothDevice target, boolean server, Events events) {
        Thread io = new Thread(()->{
            Thread writer = null;
            try {
                if (target.getBondState()!=BluetoothDevice.BOND_BONDED || closed) return;
                if (server) {
                    BluetoothAdapter adapter=context.getSystemService(BluetoothManager.class).getAdapter();
                    try (BluetoothServerSocket acceptor=adapter.listenUsingRfcommWithServiceRecord("Gangji lab", SERVICE)) {
                        listener=acceptor;
                        if (closed) return;
                        socket=acceptor.accept(30000);
                        if (!target.equals(socket.getRemoteDevice())) return;
                    }
                } else {
                    socket=target.createRfcommSocketToServiceRecord(SERVICE);
                    if (closed) return;
                    socket.connect();
                }
                if (closed || target.getBondState()!=BluetoothDevice.BOND_BONDED) return;
                DataInputStream input=new DataInputStream(socket.getInputStream());
                DataOutputStream output=new DataOutputStream(socket.getOutputStream());
                writer=new Thread(()->writeTo(output),"Gangji-write");
                writer.start();
                ready=true;
                main.post(()->{if (!closed) events.connected();});
                while (!closed) {
                    int size=input.readUnsignedShort();
                    if (size<2 || size>4096) break;
                    byte[] bytes=new byte[size];
                    input.readFully(bytes);
                    String raw=new String(bytes,StandardCharsets.UTF_8);
                    main.post(()->{if(!closed) events.packet(raw);});
                }
            } catch (IOException | SecurityException | IllegalStateException ignored) {
                // Report disconnection below. Only an application-level ACK retires a watch event.
            } finally {
                close();
                if (writer!=null) writer.interrupt();
                main.post(events::disconnected);
            }
        },"Gangji-read");
        io.start();
    }

    private void writeTo(DataOutputStream out) {
        try {
            while (!closed) {
                for (String packet:queue.take()) {
                    byte[] bytes=packet.getBytes(StandardCharsets.UTF_8);
                    if (bytes.length>4096) throw new IOException("frame size");
                    out.writeShort(bytes.length);
                    out.write(bytes);
                }
                out.flush();
            }
        } catch (IOException | InterruptedException error) { close(); }
    }
    public boolean ready() { return ready && !closed; }
    public void send(List<String> batch) {
        if (ready() && !queue.offer(batch)) close();
    }
    public void close() {
        closed=true;
        ready=false;
        quiet(listener);
        quiet(socket);
    }
    private static void quiet(Closeable c) {
        if (c!=null) try { c.close(); } catch (IOException ignored) {}
    }
}
