package com.strengthvela.training;

import android.Manifest;
import android.app.Activity;
import android.bluetooth.*;
import android.content.pm.PackageManager;
import android.os.Build;
import java.util.ArrayList;
import java.util.UUID;
import java.util.function.Consumer;

/** User-selected paired Bluetooth Heart Rate Service. Foreground display only. */
@android.annotation.SuppressLint("MissingPermission")
final class HeartLink extends BluetoothGattCallback {
    private static UUID uuid(String part){return UUID.fromString("0000"+part+"-0000-1000-8000-00805f9b34fb");}
    private volatile BluetoothGatt current;
    private final Activity activity;
    private final Consumer<String> output;
    HeartLink(Activity a,Consumer<String> callback){activity=a;output=callback;}
    private void info(String s){activity.runOnUiThread(()->{if(!activity.isDestroyed())output.accept(s);});}
    void choose(){
        if(Build.VERSION.SDK_INT>=31&&activity.checkSelfPermission(Manifest.permission.BLUETOOTH_CONNECT)!=PackageManager.PERMISSION_GRANTED){
            activity.requestPermissions(new String[]{Manifest.permission.BLUETOOTH_CONNECT},812);return;
        }
        var manager=activity.getSystemService(BluetoothManager.class);
        BluetoothAdapter adapter=manager==null?null:manager.getAdapter();
        if(adapter==null||!adapter.isEnabled()){info("蓝牙未开启");return;}
        var devices=new ArrayList<>(adapter.getBondedDevices());
        if(devices.isEmpty()){info("请先在系统中配对心率设备");return;}
        String[] names=new String[devices.size()];
        for(int i=0;i<names.length;i++)names[i]=devices.get(i).getName()==null?"设备 "+(i+1):devices.get(i).getName();
        new android.app.AlertDialog.Builder(activity).setTitle("选择已配对的心率带").setItems(names,(d,i)->{
            close();
            try{current=devices.get(i).connectGatt(activity,false,this,BluetoothDevice.TRANSPORT_LE);
                info(current==null?"连接失败":"正在连接心率带");}
            catch(RuntimeException e){info("蓝牙权限不足");}
        }).show();
    }
    void close(){
        BluetoothGatt g=current;current=null;
        if(g!=null)try{g.close();}catch(SecurityException ignored){}
        info("");
    }
    @Override public void onConnectionStateChange(BluetoothGatt g,int status,int state){
        if(g!=current)return;
        try{if(status==0&&state==BluetoothProfile.STATE_CONNECTED&&g.discoverServices())return;}
        catch(SecurityException ignored){}
        close();info("心率带已断开");
    }
    @Override public void onServicesDiscovered(BluetoothGatt g,int status){
        if(g!=current)return;
        try{
            BluetoothGattCharacteristic m=g.getService(uuid("180d")).getCharacteristic(uuid("2a37"));
            BluetoothGattDescriptor d=m.getDescriptor(uuid("2902"));
            if(!g.setCharacteristicNotification(m,true))throw new IllegalStateException();
            d.setValue(BluetoothGattDescriptor.ENABLE_NOTIFICATION_VALUE);
            if(!g.writeDescriptor(d))throw new IllegalStateException();
            info("等待心率数据");
        }catch(RuntimeException e){close();info("设备不支持标准心率服务或授权已撤销");}
    }
    @Override public void onDescriptorWrite(BluetoothGatt g,BluetoothGattDescriptor d,int status){
        if(g==current && status!=BluetoothGatt.GATT_SUCCESS){
            close();info("心率订阅未成功，请检查设备连接");
        }
    }
    @Override public void onCharacteristicChanged(BluetoothGatt g,BluetoothGattCharacteristic c){
        if(g!=current||!c.getUuid().equals(uuid("2a37")))return;
        byte[] raw=c.getValue();
        if(raw==null||raw.length<2)return;
        int value=raw[1]&255;
        if((raw[0]&1)!=0){if(raw.length<3)return;value+=(raw[2]&255)*256;}
        info(value+" bpm");
    }
}
