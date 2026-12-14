package com.strengthvela.training;

import com.strengthvela.testlink.WristFrames;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import org.json.JSONObject;
import org.json.JSONArray;

/** Desktop exercise of the unmodified Android state machine and packet splitter. */
public final class Phone {
    private static String transfer(String raw) throws Exception {
        ByteArrayOutputStream buffer = new ByteArrayOutputStream();
        WristFrames.write(new DataOutputStream(buffer),raw);
        return WristFrames.read(new DataInputStream(new ByteArrayInputStream(buffer.toByteArray())));
    }

    public static void main(String[] args) throws Exception {
        Workout workout = new Workout();
        JSONArray groups = new JSONArray();
        for (int i=0; i<10; i++) {
            JSONArray sets = new JSONArray();
            for (int j=0;j<3;j++) sets.put(Workout.set(0,400,10,0));
            groups.put(Workout.exercise("ex_0025", "杠铃卧推", sets));
        }
        JSONObject template = Wire.object("name","联调示例","moves",groups,"restSeconds",90);
        workout.start(template, System.currentTimeMillis());
        BufferedReader input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String line;
        long id = 0;
        while ((line = input.readLine()) != null) {
            JSONObject event = new JSONObject(transfer(line));
            JSONObject ack = null;
            long now = System.currentTimeMillis();
            if ("event".equals(event.optString("type"))) {
                String result = workout.apply(event, now);
                ack = Wire.object("client", event.getString("client"), "seq", event.getLong("seq"), "result", result);
            }
            String raw = Wire.object("v", Wire.VERSION, "type", "state", "at", now, "state", workout.wire(),
                "ack", ack == null ? JSONObject.NULL : ack).toString();
            JSONArray replies = new JSONArray();
            for (String packet : Wire.packets(raw, ++id)) replies.put(transfer(packet));
            System.out.println(replies);
        }
    }
}
