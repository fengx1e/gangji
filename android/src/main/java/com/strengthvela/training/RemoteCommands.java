package com.strengthvela.training;

import android.app.Activity;
import org.json.JSONArray;
import org.json.JSONObject;
import java.nio.charset.StandardCharsets;
import java.util.function.BiConsumer;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Only explicit user actions reach these endpoints. No network response can execute a phone command. */
final class RemoteCommands {
    static void perform(Activity a,JSONObject c,BiConsumer<String,String> reply){
        new Thread(()->{
            try{
                String op=c.getString("op");
                if(op.equals("model")){
                    var con=RemoteIO.connect(c.getString("url"),"POST");
                    try{
                        con.setRequestProperty("Content-Type","application/json");
                        if(!c.optString("token").isEmpty())con.setRequestProperty("Authorization","Bearer "+c.optString("token"));
                        JSONObject request=Wire.object("model",c.getString("model"),"messages",new JSONArray()
                            .put(Wire.object("role","user","content",c.getString("prompt"))));
                        con.setDoOutput(true);
                        try(var out=con.getOutputStream()){out.write(request.toString().getBytes(UTF_8));}
                        JSONObject data=new JSONObject(new String(RemoteIO.read(con.getInputStream(),1024*1024),UTF_8));
                        String answer=data.getJSONArray("choices").getJSONObject(0).getJSONObject("message").getString("content");
                        a.runOnUiThread(()->reply.accept("answer",answer));
                    }finally{con.disconnect();}
                }else if(op.equals("disable")){
                    DavJob.disable(a);a.runOnUiThread(()->reply.accept("status","已取消每日备份并清除配置"));
                }else if(op.equals("upload")||op.equals("restore")){
                    if(c.getString("password").length()<12)throw new IllegalArgumentException();
                    String file=op.equals("upload")?"":c.getString("file");
                    if(op.equals("restore")&&file.isEmpty())throw new IllegalArgumentException();
                    JSONObject restored=DavJob.transfer(a,c,file);
                    if(restored!=null)a.runOnUiThread(()->reply.accept("restore",restored.toString()));
                    else{
                        if(c.optBoolean("auto"))DavJob.schedule(a,c);
                        String status="上传成功 · "+DavJob.prefs(a).getString("file","")+(c.optBoolean("auto")?" · 已启用每日备份":"");
                        a.runOnUiThread(()->reply.accept("status",status));
                    }
                }
            }catch(Exception error){
                a.runOnUiThread(()->reply.accept("error","操作未完成，请核对 HTTPS 地址、网络、授权、文件名和备份口令。"));
            }
        },"explicit-remote-action").start();
    }
}
