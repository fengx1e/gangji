package com.strengthvela.training;

import java.io.File;
import java.nio.file.Files;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import org.junit.Test;
import static org.junit.Assert.*;

public class PhoneReleaseTest {
    private static final String SHA = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
    private static final String URL = "https://github.com/fengx1e/laiyingde/releases/download/v0.6.1/LaiYingDe-Android-0.6.1.apk";

    private static JSONObject release() {
        JSONObject apk = Wire.object("name","LaiYingDe-Android-0.6.1.apk","size",3,"id",842,
                "state","uploaded","digest","sha256:"+SHA,"browser_download_url",URL);
        JSONArray list = new JSONArray().put(Wire.object("name","LaiYingDe-Android-Watch-0.6.1.apk"))
                .put(Wire.object("name","LaiYingDe-HarmonyOS-DevEco-0.6.1.zip")).put(apk);
        return Wire.object("tag_name","v0.6.1","draft",false,"prerelease",false,"assets",list,"body","notes");
    }

    @Test public void compareOnlyStableNumericVersions() {
        assertTrue(PhoneRelease.newer("0.10.0","0.9.12"));
        assertTrue(PhoneRelease.newer("1.0.0","0.10.0"));
        assertTrue(PhoneRelease.newer("0.6.1","0.6.0"));
        for (String candidate : new String[]{"0.6.0","0.5.99","0.06.1","0.6.2-beta","0.6","0.6.100000000","1.2.3/../"})
            assertFalse(PhoneRelease.newer(candidate,"0.6.0"));
    }

    @Test public void restoreRetainsOnlyTheCorrectArtifactAndItsOfficialEndpoints() throws Exception {
        PhoneRelease r = PhoneRelease.restore(PhoneRelease.parse(release()).json().toString());
        assertEquals(URL,r.url(false));
        assertEquals("https://cnb.cool/laiyingde/downloads/-/releases/download/v0.6.1/LaiYingDe-Android-0.6.1.apk",r.url(true));
        assertEquals(3,r.size);
        assertEquals(SHA,r.sha256);
        assertEquals("notes",r.notes);
    }

    @Test public void acceptBothRepositoryNamesAroundTheRename() throws Exception {
        String old = URL.replace("/fengx1e/laiyingde/","/" + Legacy.REPOSITORY + "/");
        JSONObject root = release();
        root.getJSONArray("assets").getJSONObject(2).put("browser_download_url",old);
        PhoneRelease r = PhoneRelease.restore(PhoneRelease.parse(root).json().toString());
        assertEquals(Legacy.REPOSITORY,r.repo);
        assertEquals(old,r.url(false));
        assertEquals("https://cnb.cool/laiyingde/downloads/-/releases/download/v0.6.1/LaiYingDe-Android-0.6.1.apk",r.url(true));
        assertEquals("fengx1e/laiyingde",PhoneRelease.parse(release()).repo);
        root.getJSONArray("assets").getJSONObject(2).put("browser_download_url",URL.replace("/fengx1e/laiyingde/","/fengx1e/other/"));
        assertThrows(JSONException.class,()->PhoneRelease.parse(root));
    }

    @Test public void releaseSavedBeforeRenameSupportKeepsTheOldRepository() throws Exception {
        JSONObject saved = PhoneRelease.parse(release()).json();
        saved.remove("repo");
        assertEquals(URL.replace("/fengx1e/laiyingde/","/" + Legacy.REPOSITORY + "/"),PhoneRelease.restore(saved.toString()).url(false));
        assertThrows(JSONException.class,()->PhoneRelease.restore(saved.put("repo","someone/else").toString()));
    }

    @Test public void failClosedOnAmbiguousOrUntrustedMetadata() throws Exception {
        for (String flag : new String[]{"prerelease","draft"})
            assertThrows(JSONException.class,()->PhoneRelease.parse(release().put(flag,true)));
        for (Object[] change : new Object[][]{
            {"name","LaiYingDe-Android-Watch-0.6.1.apk"}, {"digest",JSONObject.NULL}, {"digest","sha256:bad"},
            {"size",-1},{"state","open"},{"browser_download_url",URL.replace("github.com","example.net")}
        }) {
            JSONObject root = release();
            root.getJSONArray("assets").getJSONObject(2).put((String)change[0],change[1]);
            assertThrows(JSONException.class,()->PhoneRelease.parse(root));
        }
    }

    @Test public void deltaRequiresExactSourceAndVerifiedSmallerAsset() throws Exception {
        File base = File.createTempFile("update-test", ".apk");
        try {
            Files.write(base.toPath(), "abc".getBytes(java.nio.charset.StandardCharsets.UTF_8));
            String url = URL.replace(".apk","-from-" + SHA + ".lyd");
            JSONObject patch = Wire.object("name",url.substring(url.lastIndexOf('/')+1),
                    "size",2,"state","uploaded","digest","sha256:"+SHA,"browser_download_url",url);
            JSONObject root = release();
            root.getJSONArray("assets").put(patch);
            PhoneRelease r = PhoneRelease.restore(PhoneRelease.select(root,"0.6.0",base).json().toString());
            assertTrue(r.hasPatch());
            assertEquals(2,r.patchSize);
            assertEquals(url,r.url(false,true));
            assertEquals(URL,r.url(false,false));
            assertTrue(r.url(true,true).startsWith("https://cnb.cool/laiyingde/downloads/-/"));
            assertFalse(PhoneRelease.select(root,"0.6.1",base).hasPatch());
            patch.put("size",3);
            assertFalse(PhoneRelease.select(root,"0.6.0",base).hasPatch());
            patch.put("size",2).put("browser_download_url",url.replace("github.com","example.com"));
            assertFalse(PhoneRelease.select(root,"0.6.0",base).hasPatch());
            patch.put("browser_download_url",url).put("digest","sha256:invalid");
            assertFalse(PhoneRelease.select(root,"0.6.0",base).hasPatch());
            patch.put("digest","sha256:"+SHA);
            Files.write(base.toPath(),new byte[]{1});
            assertFalse(PhoneRelease.select(root,"0.6.0",base).hasPatch());
        } finally { Files.deleteIfExists(base.toPath()); }
    }

    @Test public void corruptAndTruncatedDownloadsAreRejected() throws Exception {
        PhoneRelease release = PhoneRelease.parse(release());
        File file = File.createTempFile("update-test", ".apk");
        try {
            Files.write(file.toPath(),"abc".getBytes(java.nio.charset.StandardCharsets.UTF_8));
            assertTrue(release.matches(file));
            Files.write(file.toPath(),"abd".getBytes(java.nio.charset.StandardCharsets.UTF_8));
            assertFalse(release.matches(file));
            Files.write(file.toPath(),"ab".getBytes(java.nio.charset.StandardCharsets.UTF_8));
            assertFalse(release.matches(file));
        } finally {
            Files.deleteIfExists(file.toPath());
        }
    }
}
