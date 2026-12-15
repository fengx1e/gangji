package com.strengthvela.training;

import android.app.Activity;
import android.os.Bundle;
import android.widget.TextView;

public final class HealthInfoActivity extends Activity {
    @Override protected void onCreate(Bundle state){
        super.onCreate(state);
        TextView text=new TextView(this);
        text.setPadding(48,120,48,64);text.setTextSize(17);
        text.setText("来硬的 · 健康数据使用说明\n\n在你主动选择相关操作时，来硬的读取最近一次体重，或向 Health Connect 写入所选力量训练的起止时间。两项单独授权。体重需你确认后才保存在本机。\n\n已导入的记录可在「我的」修改或删除，若你开启备份或同步，记录也会随备份发送到你配置的服务。请在系统 Health Connect 设置中撤销访问或删除已写入的训练。撤权不会移除已有副本。\n\n拒绝授权不影响本机训练。");
        setContentView(text);
    }
}
