package com.strengthvela.training;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertThrows;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

public class CustomExercisesTest {
    private static JSONObject item(String key, String name, String part, String equip) {
        return Wire.object("k", key, "n", name, "p", part, "e", equip);
    }

    @Test public void renameReuseAndRestoreDoNotShareIdentity() throws Exception {
        String old = "lyd_c_43f35b6243f35b6243f35b6243f35b62", id = "lyd_c_0123456789abcdef0123456789abcdef";
        JSONArray list = CustomExercises.put(new JSONArray(), CustomExercises.entry(item(old, "外旋", "肩部", "绳索")));
        list = CustomExercises.put(list, CustomExercises.entry(item(old, "改名外旋", "肩部", "绳索")));
        list = CustomExercises.put(list, CustomExercises.entry(item(id, "外旋", "手臂", "哑铃")));
        JSONArray restored = new JSONArray();
        assertEquals(2, CustomExercises.merge(restored, list));
        assertEquals(0, CustomExercises.merge(restored, list));
        assertEquals("改名外旋", restored.getJSONObject(CustomExercises.find(restored, old)).getString("n"));
        assertEquals("外旋", restored.getJSONObject(CustomExercises.find(restored, id)).getString("n"));
        assertEquals(true, CustomMedia.validKey(id));
        assertEquals(true, PersonalData.validNoteKey(id));
        assertThrows(IllegalArgumentException.class, () ->
            CustomExercises.entry(item(id + "1", "外旋", "手臂", "哑铃")));
    }

    @Test public void entriesAreCheckedAndTrimmed() throws Exception {
        JSONObject clean = CustomExercises.entry(item("lyd_c_43f35b6243f35b6243f35b6243f35b62", "  绳索单臂反向飞鸟 ", "肩部", "绳索").put("extra", 1));
        assertEquals("绳索单臂反向飞鸟", clean.getString("n"));
        assertEquals(4, clean.length());
        assertThrows(IllegalArgumentException.class, () -> CustomExercises.entry(item("ex_0025", "卧推", "胸部", "杠铃")));
        assertThrows(IllegalArgumentException.class, () -> CustomExercises.entry(item("lyd_c_43f35b6243f35b6243f35b6243f35b62", " ", "肩部", "绳索")));
        assertThrows(IllegalArgumentException.class, () -> CustomExercises.entry(item("lyd_c_43f35b6243f35b6243f35b6243f35b62", "飞鸟", "脖子", "绳索")));
        assertThrows(IllegalArgumentException.class, () -> CustomExercises.entry(item("lyd_c_43f35b6243f35b6243f35b6243f35b62", "飞鸟", "肩部", "弹力带")));
    }

    @Test public void putReplacesBySameKeyAndRemoveDrops() throws Exception {
        JSONArray list = CustomExercises.put(new JSONArray(), CustomExercises.entry(item("lyd_c_00000001000000010000000100000001", "A", "胸部", "哑铃")));
        list = CustomExercises.put(list, CustomExercises.entry(item("lyd_c_00000002000000020000000200000002", "B", "背部", "绳索")));
        list = CustomExercises.put(list, CustomExercises.entry(item("lyd_c_00000001000000010000000100000001", "A2", "胸部", "杠铃")));
        assertEquals(2, list.length());
        assertEquals("A2", list.getJSONObject(0).getString("n"));
        list = CustomExercises.remove(list, "lyd_c_00000001000000010000000100000001");
        assertEquals(1, list.length());
        assertEquals("lyd_c_00000002000000020000000200000002", list.getJSONObject(0).getString("k"));
    }

    @Test public void mergeAddsOnlyValidMissingEntries() throws Exception {
        JSONArray mine = new JSONArray().put(item("lyd_c_00000001000000010000000100000001", "我的名字", "胸部", "哑铃"));
        JSONArray incoming = new JSONArray()
                .put(item("lyd_c_00000001000000010000000100000001", "别人的名字", "背部", "杠铃"))
                .put(item("lyd_c_00000002000000020000000200000002", "新动作", "核心", "自重"))
                .put(item("bad", "坏的", "核心", "自重"))
                .put("not an object");
        assertEquals(1, CustomExercises.merge(mine, incoming));
        assertEquals("我的名字", mine.getJSONObject(0).getString("n"));
        assertEquals("新动作", mine.getJSONObject(1).getString("n"));
    }

    @Test public void listIsCapped() throws Exception {
        JSONArray list = new JSONArray();
        for (int i = 0; i < CustomExercises.MAX; i++) list.put(item(String.format("lyd_c_%032x", i), "动作" + i, "胸部", "其他"));
        JSONArray full = list;
        assertThrows(IllegalArgumentException.class,
                () -> CustomExercises.put(full, CustomExercises.entry(item("lyd_c_ffffffffffffffffffffffffffffffff", "再一个", "胸部", "其他"))));
        assertEquals(0, CustomExercises.merge(list, new JSONArray().put(item("lyd_c_ffffffffffffffffffffffffffffffff", "再一个", "胸部", "其他"))));
    }

    @Test public void renamingMovesAPlanMoveOnlyForThatKey() throws Exception {
        org.json.JSONObject plan = new org.json.JSONObject("{\"name\":\"推\",\"moves\":["
                + "{\"key\":\"lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d\",\"name\":\"旧名字\",\"sets\":[]},"
                + "{\"key\":\"ex_0025\",\"name\":\"杠铃卧推\",\"sets\":[]}]}");
        org.junit.Assert.assertTrue(Templates.rename(plan, "lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", "新名字"));
        org.junit.Assert.assertEquals("新名字", plan.getJSONArray("moves").getJSONObject(0).getString("name"));
        org.junit.Assert.assertEquals("杠铃卧推", plan.getJSONArray("moves").getJSONObject(1).getString("name"));
        // Nothing to do the second time.
        org.junit.Assert.assertFalse(Templates.rename(plan, "lyd_c_1a2b3c4d1a2b3c4d1a2b3c4d1a2b3c4d", "新名字"));
    }

    @Test public void optionalLoggingMetaValidatedAndDefaultsOmitted() throws Exception {
        JSONObject defaults = CustomExercises.entry(item("lyd_c_11111111111111111111111111111111", "卧推", "胸部", "杠铃")
                .put("log", "weight_reps").put("sides", "both").put("load", "total"));
        assertEquals(4, defaults.length());

        JSONObject custom = CustomExercises.entry(item("lyd_c_22222222222222222222222222222222", "平板支撑", "核心", "自重")
                .put("log", "time").put("sides", "single").put("load", "added"));
        assertEquals("time", custom.getString("log"));
        assertEquals("single", custom.getString("sides"));
        assertEquals("added", custom.getString("load"));

        assertThrows(IllegalArgumentException.class, () -> CustomExercises.entry(
                item("lyd_c_33333333333333333333333333333333", "坏类型", "核心", "自重").put("log", "invalid")));
    }
}
