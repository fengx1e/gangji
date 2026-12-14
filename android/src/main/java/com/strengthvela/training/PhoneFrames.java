package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;
import java.util.Collection;
import java.util.function.Supplier;

/** One bridge per WebView. Training publishes a new Workout instance after each commit. */
final class PhoneFrames {
    private Workout sent;
    private String previousStatus;
    private long previousLogs;
    private boolean previousOnline, previousNode;

    String update(boolean full, Workout workout, String status, boolean online, boolean node,
                  long logRevision, Collection<String> logs, Supplier<JSONObject> pageData) {
        full |= sent == null;
        JSONObject frame = full ? pageData.get() : new JSONObject();
        if (full || sent != workout) Wire.put(frame, "workout", workout.json());
        if (full || previousLogs != logRevision) Wire.put(frame, "logs", new JSONArray(logs));
        if (full || !status.equals(previousStatus) || online != previousOnline || node != previousNode) {
            Wire.put(frame, "status", status);
            Wire.put(frame, "online", online);
            Wire.put(frame, "hasNode", node);
        }
        if (frame.length() == 0) return null;
        sent = workout;
        previousLogs = logRevision;
        previousStatus = status;
        previousOnline = online;
        previousNode = node;
        String handler = full ? "strengthUpdate" : "strengthPatch";
        return "window." + handler + "(JSON.parse(" + JSONObject.quote(frame.toString()) + "))";
    }
}
