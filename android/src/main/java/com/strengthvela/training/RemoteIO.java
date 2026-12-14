package com.strengthvela.training;

import java.io.IOException;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.net.URL;
import javax.net.ssl.HttpsURLConnection;

final class RemoteIO {
    static HttpsURLConnection connect(String address,String method)throws Exception{
        URL url=new URL(address);
        if(!"https".equals(url.getProtocol())||url.getUserInfo()!=null||url.getRef()!=null)throw new IOException();
        HttpsURLConnection https=(HttpsURLConnection)url.openConnection();
        https.setRequestMethod(method);https.setInstanceFollowRedirects(false);
        https.setConnectTimeout(15000);https.setReadTimeout(45000);
        return https;
    }
    static byte[] read(InputStream in,int max)throws IOException{
        try(in; ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] part=new byte[16384];int n;
            while((n=in.read(part))!=-1){
                if(out.size()+n>max)throw new IOException();
                out.write(part,0,n);
            }
            return out.toByteArray();
        }
    }
}
