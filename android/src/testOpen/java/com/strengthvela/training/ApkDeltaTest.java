package com.strengthvela.training;

import org.junit.Test;
import org.junit.Rule;
import org.junit.rules.TemporaryFolder;
import java.io.DataOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.util.zip.DeflaterOutputStream;
import static org.junit.Assert.*;

public class ApkDeltaTest {
    @Rule public TemporaryFolder tmp = new TemporaryFolder();

    private void hash(DataOutputStream out, File file) throws IOException {
        String value = ApkDelta.sha(file);
        for (int i=0;i<64;i+=2) out.writeByte(Integer.parseInt(value.substring(i,i+2),16));
    }

    @Test public void onlyPublishExactOutput() throws Exception {
        File base = tmp.newFile(), target = tmp.newFile(), patch = tmp.newFile();
        File result = new File(tmp.getRoot(),"result");
        Files.write(base.toPath(),new byte[]{1,2,3});
        Files.write(target.toPath(),new byte[]{2,3,4});
        for (int offset : new int[]{-1,0,2,1}) {
            try (DataOutputStream out = new DataOutputStream(new DeflaterOutputStream(new FileOutputStream(patch)))) {
                out.writeInt(0x474a4431);
                hash(out,base);
                hash(out,target);
                out.writeLong(3);
                out.writeByte(1); out.writeInt(2); out.writeLong(offset);
                out.writeByte(0); out.writeInt(1); out.writeByte(4);
            }
            if (offset == 1) {
                ApkDelta.apply(base,patch,result,ApkDelta.sha(base),ApkDelta.sha(target),3);
                assertArrayEquals(Files.readAllBytes(target.toPath()), Files.readAllBytes(result.toPath()));
            } else {
                assertThrows(IOException.class,()->ApkDelta.apply(base,patch,result,ApkDelta.sha(base),ApkDelta.sha(target),3));
                assertFalse(result.exists());
            }
            assertFalse(new File(result + ".part").exists());
        }
        Files.write(patch.toPath(),new byte[]{1,2});
        assertThrows(IOException.class,()->ApkDelta.apply(base,patch,result,ApkDelta.sha(base),ApkDelta.sha(target),3));
        assertArrayEquals(Files.readAllBytes(target.toPath()), Files.readAllBytes(result.toPath()));
    }
}
