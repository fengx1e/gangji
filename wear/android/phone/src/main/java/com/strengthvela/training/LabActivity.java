package com.strengthvela.training;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.os.Bundle;
import com.strengthvela.testlink.Peer;

public final class LabActivity extends Activity {
    @Override protected void onCreate(Bundle bundle) {
        super.onCreate(bundle);
        if (getIntent().getBooleanExtra("choose",false)) { pick(); return; }
        new AlertDialog.Builder(this)
            .setTitle("来硬的联调")
            .setMessage("可先在手机上体验训练。连接手表时请仅使用模拟数据。")
            .setPositiveButton("本机试用",(dialog,which)->enter())
            .setNegativeButton("连接手表",(dialog,which)->pick())
            .setOnCancelListener(dialog->finish())
            .show();
    }
    private void enter() {
        startActivity(new Intent(this,MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP));
        finish();
    }
    private void pick() {
        Peer.choose(this,d->{
            Training.get(this).link.select(d);
            enter();
        },this::finish);
    }
    @Override public void onRequestPermissionsResult(int code,String[] perms,int[] grants) {
        super.onRequestPermissionsResult(code,perms,grants);
        if (code==61 && grants.length>0 && grants[0]==0) pick(); else finish();
    }
}
