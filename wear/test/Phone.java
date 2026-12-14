package com.strengthvela.training;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import org.json.JSONObject;
import org.json.JSONArray;

/** Desktop exercise of the unmodified Android state machine and packet splitter. */
public final class Phone {
    public static void main(String[] args) throws Exception {
        Workout workout = new Workout();
        JSONObject template = Workout.defaultTemplate();
        for (int i=0; i<7; i++) template.getJSONArray("moves").put(
            Workout.defaultTemplate().getJSONArray("moves").getJSONObject(0));
        workout.start(template, System.currentTimeMillis());
        BufferedReader input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String line;
        long id = 0;
        while ((line = input.readLine()) != null) {
            JSONObject event = new JSONObject(line);
            JSONObject ack = null;
            long now = System.currentTimeMillis();
            if ("event".equals(event.optString("type"))) {
                String result = workout.apply(event, now);
                ack = Wire.object("client", event.getString("client"), "seq", event.getLong("seq"), "result", result);
            }
            String raw = Wire.object("v", Wire.VERSION, "type", "state", "at", now, "state", workout.wire(),
                "ack", ack == null ? JSONObject.NULL : ack).toString();
            System.out.println(new JSONArray(Wire.packets(raw, ++id)));
        }
    }
}
