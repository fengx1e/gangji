package com.strengthvela.training;

import java.nio.ByteBuffer;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import javax.crypto.Cipher;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.GCMParameterSpec;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/** LYV1 (older snapshots: Legacy.VAULT_MAGIC) || random salt || nonce || authenticated ciphertext. */
final class Vault {
    private static final int MAGIC=0x4c595631; // "LYV1"
    private static Cipher cipher(char[] password,byte[] salt,byte[] nonce,int mode) throws GeneralSecurityException{
        PBEKeySpec spec=new PBEKeySpec(password,salt,600000,256);
        byte[] raw=SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();
        spec.clearPassword();
        Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(mode,new SecretKeySpec(raw,"AES"),new GCMParameterSpec(128,nonce));
        java.util.Arrays.fill(raw,(byte)0);
        return cipher;
    }
    static byte[] seal(byte[] data,char[] password)throws GeneralSecurityException{
        byte[] salt=new byte[16],nonce=new byte[12];
        SecureRandom r=new SecureRandom();r.nextBytes(salt);r.nextBytes(nonce);
        byte[] body=cipher(password,salt,nonce,Cipher.ENCRYPT_MODE).doFinal(data);
        return ByteBuffer.allocate(32+body.length).putInt(MAGIC).put(salt).put(nonce).put(body).array();
    }
    static byte[] open(byte[] data,char[] password)throws GeneralSecurityException{
        ByteBuffer buffer=ByteBuffer.wrap(data);
        int magic=data.length<48?0:buffer.getInt();
        if(magic!=MAGIC&&magic!=Legacy.VAULT_MAGIC)throw new GeneralSecurityException();
        byte[] salt=new byte[16],nonce=new byte[12];buffer.get(salt).get(nonce);
        return cipher(password,salt,nonce,Cipher.DECRYPT_MODE).doFinal(data,32,data.length-32);
    }
}
