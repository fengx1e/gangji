package com.strengthvela.wrist;

import android.app.Activity;
import android.graphics.Color;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import com.strengthvela.testlink.Peer;
import java.util.Collections;
import org.json.JSONObject;

public final class WorkoutFace extends Activity {
    private WebView web;
    private Peer peer;
    private boolean picking;
    @Override protected void onCreate(Bundle bundle) {
        super.onCreate(bundle);
        if (WebView.getCurrentWebViewPackage()==null) {
            android.widget.TextView message=new android.widget.TextView(this);
            message.setGravity(android.view.Gravity.CENTER);
            message.setText("此设备缺少可用的系统 WebView，无法运行来硬的腕上");
            setContentView(message);
            return;
        }
        web=new WebView(this);
        web.setBackgroundColor(Color.BLACK);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setBlockNetworkLoads(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return true;}
        });
        web.addJavascriptInterface(new Bridge(),"Wrist");
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }
    private void select() {
        if (peer!=null||picking||isFinishing()) return;
        picking=true;
        Peer.choose(this,target->{
            picking=false;
            Peer socket=new Peer();
            peer=socket;
            Toast.makeText(this,"请在手机打开来硬的",Toast.LENGTH_SHORT).show();
            socket.open(getApplicationContext(),target,true,new Peer.Events(){
                public void connected(){
                    if(peer==socket) web.evaluateJavascript("connected()",null);
                }
                public void packet(String s){
                    if(peer==socket) web.evaluateJavascript("receive("+JSONObject.quote(s)+")",null);
                }
                public void disconnected(){
                    if(peer!=socket) return;
                    peer=null;
                    Toast.makeText(WorkoutFace.this,"蓝牙已断开，轻点顶部重连",Toast.LENGTH_SHORT).show();
                }
            });
        },()->picking=false);
    }
    @Override public void onRequestPermissionsResult(int code,String[] perms,int[] grants) {
        super.onRequestPermissionsResult(code,perms,grants);
        picking=false;
        if(code==Peer.REQUEST_CONNECT && grants.length>0 && grants[0]==0) select();
    }
    @Override protected void onDestroy(){
        if(peer!=null)peer.close();
        peer=null;
        if(web!=null)web.destroy();
        super.onDestroy();
    }
    public final class Bridge {
        @JavascriptInterface public String read() {
            android.content.SharedPreferences prefs = getSharedPreferences("wrist", 0);
            String raw = prefs.getString("data", "");
            if (!raw.contains("\"archive\"") && !raw.contains("\"local\"")) return raw;
            try {
                JSONObject data = new JSONObject(raw);
                if (!data.has("local") && !data.has("archive")) return raw;
                // Back up former watch-only records outside the active preferences file.
                if (!data.isNull("local") || data.getJSONArray("archive").length() > 0) {
                    if (!getSharedPreferences("wrist_legacy", 0).edit().putString("data", raw).commit())
                        return "invalid";
                }
                data.remove("local");
                data.remove("archive");
                String slim = data.toString();
                return prefs.edit().putString("data", slim).commit() ? slim : "invalid";
            } catch (org.json.JSONException error) {
                return "invalid";
            }
        }
        @JavascriptInterface public boolean write(String value){return getSharedPreferences("wrist",0).edit().putString("data",value).commit();}
        @JavascriptInterface public void connect(){runOnUiThread(WorkoutFace.this::select);}
        @JavascriptInterface public void disconnect(){
            runOnUiThread(()->{if(peer!=null)peer.close(); peer=null;});
        }
        @JavascriptInterface public void light(boolean keep){runOnUiThread(()->web.setKeepScreenOn(keep));}
        @JavascriptInterface public void send(String text){
            runOnUiThread(()->{if(peer!=null)peer.send(Collections.singletonList(text));});
        }
    }
}
