package com.strengthvela.training;

import java.io.File;
import java.nio.file.Files;

/** Exercise the actual Android decoder on the release runner, before any patch is uploaded. */
public final class VerifyDelta {
    public static void main(String[] args) throws Exception {
        File base = new File(args[0]), target = new File(args[1]);
        File patch = new File(args[2]), output = new File(args[3]);
        if (output.exists()) throw new IllegalArgumentException("Output exists");
        ApkDelta.apply(base,patch,output,ApkDelta.sha(base),ApkDelta.sha(target),target.length());
        if (Files.mismatch(output.toPath(),target.toPath()) != -1) throw new AssertionError("APK mismatch");
        System.out.println("Exact match: " + target.length() + " bytes " + ApkDelta.sha(output));
    }
}
