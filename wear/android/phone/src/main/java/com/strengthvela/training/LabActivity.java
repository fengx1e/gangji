package com.strengthvela.training;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import com.strengthvela.testlink.Peer;

public final class LabActivity extends Activity {
    @Override protected void onCreate(Bundle bundle) {
        super.onCreate(bundle);
        pick();
    }
    private void pick() {
        Peer.choose(this,d->{
            Training.get(this).link.select(d);
            startActivity(new Intent(this,MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP));
            finish();
        },this::finish);
    }
    @Override public void onRequestPermissionsResult(int code,String[] perms,int[] grants) {
        super.onRequestPermissionsResult(code,perms,grants);
        if (code==61 && grants.length>0 && grants[0]==0) pick(); else finish();
    }
}
