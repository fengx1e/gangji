package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;
import org.teavm.jso.JSExport;

/** JS passes a detached snapshot. Return a replacement only for a valid operation. */
public final class PhoneCore {
    private PhoneCore() {}

    @JSExport
    public static String reduceWorkout(String snapshot, String raw, double timestamp) {
        try {
            JSONObject cmd = new JSONObject(raw);
            String action = cmd.getString("action");
            long now = (long) timestamp;
            Workout w = snapshot.isEmpty() ? new Workout() : Workout.read(new JSONObject(snapshot));
            String result = Workout.OK;
            switch (action) {
                case "journal" -> {
                    Workout record = HistoryChanges.apply(snapshot.isEmpty() ? null : w, cmd, now);
                    return Wire.object("record", record == null ? JSONObject.NULL : record.json()).toString();
                }
                case "undoLive" -> w = w.undo(Workout.read(cmd.getJSONObject("previous")),cmd,now);
                case "initial" -> { }
                case "presets" -> { return Wire.object("plans", StarterPlans.create()).toString(); }
                case "plan" -> {
                    return Wire.object("plan", Templates.parse(cmd.getJSONObject("template"), false)).toString();
                }
                case "start" -> {
                    if (w.active()) return error("已有进行中的训练");
                    w.start(Templates.parse(cmd.getJSONObject("template"), true), now);
                }
                case "editHistory" -> {
                    if (w.active() || !w.session.equals(cmd.getString("session"))) return error("找不到训练记录");
                    JSONArray moves = cmd.getJSONArray("moves");
                    for (int i = 0; i < moves.length(); ++i) Templates.validateMove(moves.getJSONObject(i));
                    w.editFinished(moves, cmd.has("marks") ? cmd.getJSONObject("marks") : new JSONObject(),
                        cmd.has("notes") ? cmd.getJSONObject("notes") : new JSONObject());
                }
                default -> {
                    if (!w.active() || !w.session.equals(cmd.optString("session"))) return error("训练已切换或结束");
                    switch (action) {
                        case "finish", "discard" -> w.end(now, action.equals("finish"));
                        case "edit" -> {
                            String op = cmd.getString("op");
                            if ("finish".equals(op)) return error("请确认是否保存训练");
                            result = w.apply(Wire.object("epoch", w.epoch, "session", w.session, "op", op,
                                "i", cmd.getInt("id"), "expected", cmd.getInt("expected"), "value", cmd.getInt("value"),
                                "at", now, "token", cmd.optLong("token")), now);
                        }
                        case "previewEvent" -> {
                            JSONObject event = cmd.getJSONObject("event");
                            if (!"preview".equals(event.optString("client")) || "finish".equals(event.optString("op")))
                                return error("预览操作无效");
                            result = w.apply(event, now);
                        }
                        default -> {
                            if (action.equals("addMove") || action.equals("replace")) Templates.validateMove(cmd);
                            result = w.structure(cmd,now);
                        }
                    }
                }
            }
            if (!Workout.OK.equals(result)) return error("训练状态已变化或输入无效，请重试");
            JSONObject out = Wire.object("workout", w.json(), "wire", w.wire());
            if ("finish".equals(action) && cmd.optBoolean("update") && w.templateId > 0)
                Wire.put(out, "plan", Templates.parse(w.template(), false));
            return out.toString();
        } catch (JSONException | RuntimeException ex) {
            return error(ex instanceof IllegalArgumentException ? ex.getMessage() : "训练数据格式有误");
        }
    }

    @JSExport
    public static String updatePersonal(String snapshot, String raw, String today) {
        try {
            JSONObject p = new JSONObject(snapshot), c = new JSONObject(raw);
            JSONArray history = p.getJSONArray("measurements"), custom = p.getJSONArray("customExercises");
            switch (c.getString("action")) {
                case "saveProfile" -> {
                    p.put("name", c.optString("name").trim());
                    history = BodyRecords.upsert(history, today, c);
                }
                case "editMeasurement" -> history = BodyRecords.edit(history, c.getString("day"), c.getJSONObject("values"));
                case "deleteMeasurement" -> history = BodyRecords.remove(history, c.getString("day"));
                case "saveGyms" -> p.put("gyms", GymProfiles.checked(c.getJSONObject("gyms")));
                case "saveBodyFields" -> p.put("fields", BodyRecords.fields(c.getJSONArray("fields")));
                case "importPlan" -> CustomExercises.merge(custom, c.getJSONArray("custom"));
                case "saveCustomExercise" -> custom = CustomExercises.put(custom, CustomExercises.entry(c.getJSONObject("exercise")));
                case "deleteCustomExercise" -> custom = CustomExercises.remove(custom, c.getString("key"));
                default -> { return error("不支持的操作"); }
            }
            JSONObject latest = BodyRecords.latest(history);
            p.put("latest", latest == null ? new JSONObject() : latest);
            p.put("measurements", history);
            p.put("customExercises", custom);
            return Wire.object("personal", p).toString();
        } catch (JSONException | RuntimeException e) {
            return error(e instanceof IllegalArgumentException ? e.getMessage() : "记录格式有误");
        }
    }

    private static String error(String message) {
        return Wire.object("error", message == null ? "输入无效" : message).toString();
    }
}
