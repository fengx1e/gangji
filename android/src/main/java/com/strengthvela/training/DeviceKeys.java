package com.strengthvela.training;

import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import java.io.IOException;
import java.security.GeneralSecurityException;
import java.security.KeyStore;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

final class DeviceKeys {
    private static final String KEYSTORE="AndroidKeyStore";
    static synchronized SecretKey secret(String alias) throws GeneralSecurityException {
        try {
            KeyStore store = KeyStore.getInstance(KEYSTORE);
            store.load(null);
            if (store.getEntry(alias, null) instanceof KeyStore.SecretKeyEntry entry) return entry.getSecretKey();
        } catch (IOException unreadable) {
            throw new GeneralSecurityException(unreadable);
        }
        KeyGenerator generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, KEYSTORE);
        generator.init(new KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_ENCRYPT | KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256).build());
        return generator.generateKey();
    }

    /** The alias to read with: legacy while only a key saved before the rename exists. */
    static synchronized String readable(String alias, String legacy) throws GeneralSecurityException {
        KeyStore store = load();
        return !store.containsAlias(alias) && store.containsAlias(legacy) ? legacy : alias;
    }

    static synchronized void delete(String alias) throws GeneralSecurityException {
        KeyStore store = load();
        if (store.containsAlias(alias)) store.deleteEntry(alias);
    }

    private static KeyStore load() throws GeneralSecurityException {
        try {
            KeyStore store = KeyStore.getInstance(KEYSTORE);
            store.load(null);
            return store;
        } catch (IOException unreadable) {
            throw new GeneralSecurityException(unreadable);
        }
    }

}
