package com.strengthvela.training;

import android.content.pm.PackageManager;
import org.junit.Test;
import static org.junit.Assert.*;

public class ApkDownloadTest {
    @SuppressWarnings("deprecation")
    @Test public void archiveCertificatesAreRequestedInAFormEverySystemReads() {
        // Without the old flag, Android 9, 10 and early 13 return no signer for an APK file and every update fails.
        for (int sdk = 26; sdk <= 36; sdk++) {
            int flags = ApkDownload.signatureFlags(sdk);
            assertTrue("API " + sdk, (flags & PackageManager.GET_SIGNATURES) != 0);
            assertEquals("API " + sdk, sdk >= 28, (flags & PackageManager.GET_SIGNING_CERTIFICATES) != 0);
        }
    }
}
