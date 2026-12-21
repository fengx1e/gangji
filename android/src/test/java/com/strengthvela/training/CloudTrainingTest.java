package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import org.junit.Test;

import java.util.HashMap;
import java.util.Map;

import static org.junit.Assert.*;

public class CloudTrainingTest {
    @Test public void exportKeepsOnlySharedSettingsAndActiveProfiles() {
        JSONObject settings = Wire.object("interval","private","gymLog","private","watchPlans","private",
                "rack_other",Wire.object("step",1), "rack_default",Wire.object("bar",20,"machines","private"),
                "favorites",new JSONArray().put("ex_0025"));
        JSONObject result = CloudTraining.export(GymProfiles.empty(),settings);
        assertFalse(result.toString().contains("private"));
        assertFalse(result.has("rack_other"));
        assertEquals(20,result.optJSONObject("rack_default").optInt("bar"));
        assertTrue(result.has("favorites"));
    }

    @Test public void importedNestedExtrasNeverLeaveThePhone() throws JSONException {
        JSONObject tools = Wire.object(
                "folders", new JSONArray().put(Wire.object("name","A","ids",new JSONArray(),"extra","private")),
                "schedule", Wire.object("method","fixed","since",1,"week",new JSONArray("[0,1,0,1,0,1,0]"),
                        "order",new JSONArray().put(Wire.object("extra","private"))),
                "rack_default", Wire.object("stock",new JSONArray().put(new JSONArray().put(2.5).put(1).put("private"))),
                "reminder", Wire.object("at","08:30","gap",2,"extra","private"),
                "favorites", new JSONArray().put("ex_0025"));
        JSONObject safe = CloudTraining.export(GymProfiles.empty(), tools);
        assertFalse(safe.toString().contains("private"));
        assertTrue(safe.has("favorites"));
        tools.getJSONObject("reminder").remove("extra");
        tools.getJSONObject("schedule").put("order", new JSONArray("[1]"));
        safe = CloudTraining.export(GymProfiles.empty(), tools);
        assertTrue(safe.has("schedule"));
        assertTrue(safe.has("reminder"));
    }

    static final class Phone extends GptChangesTest.Phone {
        boolean allowed;
        final Map<String,Object> values = new HashMap<>();
        @Override public boolean sharing() { return allowed; }
        @Override public Object setting(String field,String key) { return values.get(field+key); }
        @Override public void setting(String field,String key,Object value) { values.put(field+key,value); }
    }

    private static JSONObject change(String field,Object value) {
        return Wire.object("type","trainingSetting","field",field,"value",value,"expected",JSONObject.NULL);
    }

    @Test public void checkPermissionAndLocalValueAtApplicationTime() throws JSONException {
        Phone phone = new Phone();
        JSONObject op = change("favorites",new JSONArray().put("ex_0025"));
        assertThrows(IllegalArgumentException.class,()->GptChanges.apply(phone,op,1));
        phone.allowed = true;
        assertThrows(IllegalArgumentException.class,()->GptChanges.apply(phone,change("watchPlans",new JSONArray()),1));
        JSONObject undo = GptChanges.apply(phone,op,1).undo();
        assertThrows(IllegalArgumentException.class,()->GptChanges.apply(phone,op,2));
        GptChanges.apply(phone,undo,3);
        assertTrue(CloudTraining.same(null,phone.values.get("favorites")));
        assertTrue(CloudTraining.same(Wire.object("x",2.0,"y",1),Wire.object("y",1,"x",2)));
    }

    @Test public void applyAndRestoreEachSettingWithPlanReferences() throws JSONException {
        Phone phone = new Phone();
        phone.allowed = true;
        phone.values.put("gyms", GymProfiles.empty());
        phone.plans.put(7L,Wire.object("id",7,"name","A"));
        JSONObject custom = Wire.object("k","lyd_c_12345678123456781234567812345678","n","测试","p","肩部","e","其他");
        for (JSONObject op : new JSONObject[]{
                change("custom",custom).put("key","lyd_c_12345678123456781234567812345678"),
                change("exercisePref",Wire.object("load","one","splitSides",true)).put("key","ex_0025"),
                change("excluded",new JSONArray().put("ex_0025")),
                change("gyms",Wire.object("active","a","items",new JSONArray().put(
                        Wire.object("id","a","name","测试","equipment",new JSONArray().put("bb")))))
                        .put("expected",GymProfiles.empty()),
                change("rack_default",Wire.object("step",1.25,"bar",20,"stock",new JSONArray("[[2.5,2]]"))),
                change("schedule",Wire.object("method","fixed","week",new JSONArray("[0,7,0,0,7,0,0]"),
                        "since",1,"exceptions",Wire.object("2026-01-02",7))),
                change("schedule",Wire.object("method","rotate","order",new JSONArray("[7]"),"since",1,"defer","2026-01-02")),
                change("reminder",Wire.object("at","19:30","gap",3)),
                change("folders",new JSONArray().put(Wire.object("name","训练","ids",new JSONArray("[7]"))))
        }) {
            JSONObject undo = GptChanges.apply(phone,op,1).undo();
            assertTrue(CloudTraining.same(op.get("value"),phone.setting(op.getString("field"),op.optString("key"))));
            GptChanges.apply(phone,undo,2);
        }
        JSONObject missing = change("schedule",Wire.object("method","rotate","order",new JSONArray("[8]"),"since",1));
        assertThrows(IllegalArgumentException.class,()->GptChanges.apply(phone,missing,3));
        assertThrows(IllegalArgumentException.class,()->GptChanges.apply(phone,change("rack_default",Wire.object("bar",-1)),3));
    }
}
