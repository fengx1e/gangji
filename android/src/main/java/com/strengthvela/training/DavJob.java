package com.strengthvela.training;

import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.util.Base64;
import org.json.JSONObject;
import java.io.IOException;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.URL;
import javax.net.ssl.HttpsURLConnection;
import javax.crypto.Cipher;
import javax.crypto.spec.GCMParameterSpec;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Opt-in, append-only WebDAV snapshots. No pruning or remote deletion. */
public final class DavJob extends JobService {
    private static final int ID=73061;
    private static final String ALIAS="laiyingde-dav";
    private volatile Thread worker;
    static SharedPreferences prefs(Context c){return c.getSharedPreferences("private-dav",MODE_PRIVATE);}
    static String status(Context c){return prefs(c).getString("status","未启用");}
    static void disable(Context c){
        c.getSystemService(JobScheduler.class).cancel(ID);
        prefs(c).edit().clear().apply();
    }
    static void schedule(Context c,JSONObject config)throws Exception{
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE,DeviceKeys.secret(ALIAS));
        String value=Base64.encodeToString(cipher.doFinal(config.toString().getBytes(UTF_8)),Base64.NO_WRAP);
        prefs(c).edit().putString("data",value).putString("iv",Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP))
                .putString("status","已安排每日备份").apply();
        JobInfo job=new JobInfo.Builder(ID,new ComponentName(c,DavJob.class))
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPeriodic(86400000L).setPersisted(true).build();
        if(c.getSystemService(JobScheduler.class).schedule(job)!=JobScheduler.RESULT_SUCCESS){disable(c);throw new IOException();}
    }
    static JSONObject readConfig(Context c)throws Exception{
        SharedPreferences p=prefs(c);
        String alias=DeviceKeys.readable(ALIAS,Legacy.DAV_KEY_ALIAS);
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.DECRYPT_MODE,DeviceKeys.secret(alias),new GCMParameterSpec(128,Base64.decode(p.getString("iv",""),Base64.NO_WRAP)));
        JSONObject config=new JSONObject(new String(cipher.doFinal(Base64.decode(p.getString("data",""),Base64.NO_WRAP)),UTF_8));
        if(!alias.equals(ALIAS)){
            // Saved before the rename: seal again under the new key, then drop the old one.
            Cipher seal=Cipher.getInstance("AES/GCM/NoPadding");
            seal.init(Cipher.ENCRYPT_MODE,DeviceKeys.secret(ALIAS));
            p.edit().putString("data",Base64.encodeToString(seal.doFinal(config.toString().getBytes(UTF_8)),Base64.NO_WRAP))
                    .putString("iv",Base64.encodeToString(seal.getIV(),Base64.NO_WRAP)).commit();
            DeviceKeys.delete(alias);
        }
        return config;
    }
    static JSONObject transfer(Context c,JSONObject config,String filename)throws Exception{
        boolean upload=filename.isEmpty();
        long now=System.currentTimeMillis();
        String file=upload?"laiyingde-"+now+"-"+java.util.UUID.randomUUID().toString().substring(0,8)+".lyv":filename;
        if(!file.matches("laiyingde-[0-9]+-[a-f0-9]{8}[.]lyv")&&!file.matches(Legacy.DAV_FILE))throw new IOException();
        String base=config.getString("url");
        if(new URL(base).getQuery()!=null)throw new IOException();
        HttpsURLConnection connection=RemoteIO.connect(base+(base.endsWith("/")?"":"/")+file,upload?"PUT":"GET");
        try{
            String credentials=config.getString("user")+":"+config.getString("pass");
            connection.setRequestProperty("Authorization","Basic "+Base64.encodeToString(credentials.getBytes(UTF_8),Base64.NO_WRAP));
            char[] password=config.getString("password").toCharArray();
            if(upload){
                byte[] data;
                try(WorkoutStore store=new WorkoutStore(c)){
                    JSONObject payload=Backup.build(Backup.appInfo(c),store.templates(),store.history(),new PersonalData(c).backup(),now);
                    data=payload.toString().getBytes(UTF_8);
                }
                if(data.length>Backup.MAX_BYTES)throw new IOException();
                byte[] encrypted=Vault.seal(data,password);
                if(Thread.currentThread().isInterrupted())throw new IOException();
                connection.setRequestProperty("If-None-Match","*");
                connection.setRequestProperty("Content-Type","application/octet-stream");
                connection.setDoOutput(true);connection.setFixedLengthStreamingMode(encrypted.length);
                try(var out=connection.getOutputStream()){out.write(encrypted);}
                int status=connection.getResponseCode();
                if(status!=200&&status!=201&&status!=204)throw new IOException();
                prefs(c).edit().putString("status","最近成功 · "+file).putString("file",file).apply();
                return null;
            }
            if(connection.getResponseCode()!=200)throw new IOException();
            return new JSONObject(new String(Vault.open(RemoteIO.read(connection.getInputStream(),Backup.MAX_BYTES+48),password),UTF_8));
        }finally{connection.disconnect();}
    }
    @Override public boolean onStartJob(JobParameters params){
        worker=new Thread(()->{
            boolean retry=false;
            try {transfer(this,readConfig(this),"");}
            catch(Exception failed){
                retry=true;
                if(prefs(this).contains("data"))prefs(this).edit().putString("status","上次备份失败，请检查配置").apply();
            }
            if(!Thread.currentThread().isInterrupted())jobFinished(params,retry);
        },"dav-snapshot");
        worker.start();return true;
    }
    @Override public boolean onStopJob(JobParameters params){if(worker!=null)worker.interrupt();return prefs(this).contains("data");}
}
