package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;

/** Converts optional template fields at the boundary. Active and watch rows stay four integers. */
final class PlanSet {
    private PlanSet() {}

    static JSONArray encode(int id, int weight, int count, int done, String type, int distance, String side) {
        JSONArray row = Workout.set(id, weight, count, done);
        if (!type.isEmpty() || distance > 0 || !side.isEmpty()) row.put(type);
        if (distance > 0 || !side.isEmpty()) row.put(distance);
        if (!side.isEmpty()) row.put(side);
        return row;
    }

    static JSONArray targets(JSONArray row, JSONObject target) {
        if(target==null)return row;
        while(row.length()<7)row.put(row.length()==5?0:"");
        row.put(checked(target));
        return row;
    }
    static JSONObject checked(JSONObject raw) {
        int min=raw.optInt("min"), max=raw.optInt("max");
        double effort=raw.optDouble("effort",0);
        if(min<0 || max<min || max>Workout.MAX_REPS ||
            effort!=0 && (effort<6 || effort>10 || effort*2!=Math.rint(effort*2)))throw new IllegalArgumentException("组目标无效");
        JSONObject target=Wire.object("min",min,"max",max,"effort",effort);
        if(raw.has("pct")){
            // Weight written as a share of the estimated 1RM; the page resolves it when a workout starts.
            int pct=raw.optInt("pct",-1);
            if(pct<30||pct>110)throw new IllegalArgumentException("1RM 百分比无效");
            Wire.put(target,"pct",pct);
        }
        if(raw.has("rest")){
            int rest=raw.optInt("rest",-1);
            if(rest<0||rest>900)throw new IllegalArgumentException("组间休息无效");
            Wire.put(target,"rest",rest);
        }
        return target;
    }

    static String side(JSONArray row, JSONObject move) {
        if (row.length() <= 6) return "";
        String side = row.optString(6);
        if(side.isEmpty() && row.optJSONObject(7)!=null)return "";
        if (!Workout.isSetSide(side) || !"single".equals(Workout.sidesOf(move)))
            throw new IllegalArgumentException("左右分记设置无效");
        return side;
    }

    static JSONObject fromMark(JSONObject mark) {
        if (mark == null) return null;
        JSONObject t=mark.optJSONObject("target");
        if (!mark.has("rest")) return t;
        JSONObject result=t==null?Wire.object("min",0,"max",0,"effort",0):checked(t);
        Wire.put(result,"rest",mark.optInt("rest"));
        return result;
    }

    static JSONObject marks(JSONArray row, JSONObject move) {
        JSONObject mark = new JSONObject();
        if (Workout.isSetType(row.optString(4))) Wire.put(mark, "t", row.optString(4));
        int distance = row.optInt(5, 0);
        if (distance > 0 && distance <= Workout.MAX_DISTANCE) Wire.put(mark, "d", distance);
        String side = side(row, move);
        if (!side.isEmpty()) Wire.put(mark, "side", side);
        if(row.optJSONObject(7)!=null){
            JSONObject target=checked(row.optJSONObject(7));
            if(target.has("rest"))Wire.put(mark,"rest",target.remove("rest"));
            Wire.put(mark,"target",target);
        }
        return mark;
    }
}
