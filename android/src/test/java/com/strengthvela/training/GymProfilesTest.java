package com.strengthvela.training;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertThrows;
import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

public class GymProfilesTest {
    private JSONObject gym(String id, String name) {
        return Wire.object("id", id, "name", name, "equipment", new JSONArray().put("db").put("db"));
    }

    @Test public void checkedNormalizesAndRejectsDanglingOrDuplicateIds() throws Exception {
        JSONArray items = new JSONArray().put(gym("home", "  家里 "));
        JSONObject data = Wire.object("active", "home", "items", items);
        JSONObject saved = GymProfiles.checked(data).getJSONArray("items").getJSONObject(0);
        assertEquals("家里", saved.getString("name"));
        assertEquals(1, saved.getJSONArray("equipment").length());
        assertThrows(IllegalArgumentException.class, () -> GymProfiles.checked(Wire.object("active", "gone", "items", items)));
        items.put(gym("home", "公司"));
        assertThrows(IllegalArgumentException.class, () -> GymProfiles.checked(data));
        items.put(1, gym("bad key", "公司"));
        assertThrows(IllegalArgumentException.class, () -> GymProfiles.checked(data));
    }

    @Test public void loadingChoicesSurviveBackupMergeAndStayBoundToSelectedEquipment() throws Exception {
        JSONObject item = gym("home", "家里").put("equipment",new JSONArray().put("shoulder").put("quad").put("db"))
                .put("loading", Wire.object("shoulder","plate","quad","pin","db","invalid","absent","both"));
        JSONObject data = Wire.object("active","home","items",new JSONArray().put(item));
        JSONObject restored = GymProfiles.merge(GymProfiles.empty(), data);
        JSONObject kinds = restored.getJSONArray("items").getJSONObject(0).getJSONObject("loading");
        assertEquals(2, kinds.length());
        assertEquals("plate", kinds.getString("shoulder"));
        assertEquals("pin", kinds.getString("quad"));
    }

    @Test public void restoreOnlyAddsMissingGymsAndRetainsLocalSelection() throws Exception {
        JSONObject local = Wire.object("active", "home", "items", new JSONArray().put(gym("home", "本机")));
        JSONObject backup = Wire.object("active", "away", "items", new JSONArray()
                .put(gym("home", "旧名")).put(gym("away", "公司")));
        assertEquals("away", GymProfiles.merge(GymProfiles.empty(), backup).getString("active"));
        JSONObject merged = GymProfiles.merge(local, backup);
        assertEquals("home", merged.getString("active"));
        assertEquals("本机", merged.getJSONArray("items").getJSONObject(0).getString("name"));
        assertEquals(2, GymProfiles.merge(merged, backup).getJSONArray("items").length());
    }
}
