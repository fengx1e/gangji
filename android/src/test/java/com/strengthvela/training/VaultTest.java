package com.strengthvela.training;

import org.junit.Test;
import java.security.GeneralSecurityException;
import static org.junit.Assert.*;
public class VaultTest {
    @Test public void opensOnlyIntactSnapshotsWithTheRightPassword() throws Exception{
        char[] key="example password".toCharArray();
        byte[] data={42,0,1,2};
        byte[] bytes=Vault.seal(data,key);
        assertArrayEquals(data,Vault.open(bytes,key));
        assertThrows(GeneralSecurityException.class,()->Vault.open(bytes,"wrong".toCharArray()));
        java.nio.ByteBuffer.wrap(bytes).putInt(0x12345678);
        assertThrows(GeneralSecurityException.class,()->Vault.open(bytes,key));
        byte[] damaged=Vault.seal(data,key);
        damaged[damaged.length-1]^=1;
        assertThrows(GeneralSecurityException.class,()->Vault.open(damaged,key));
    }
}
