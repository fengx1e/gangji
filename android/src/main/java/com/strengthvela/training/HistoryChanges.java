package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Offline journal writes. Validation is shared by Android and the local Harmony host. */
final class HistoryChanges {
    static Workout apply(Workout old, JSONObject change, long now) throws JSONException {
        String id = change.getString("session");
        if (old == null ? change.has("expected") : !old.session.equals(id) || old.rev != change.optLong("expected",-1))
            throw new IllegalArgumentException("记录已变化，请刷新后重试");
        if (change.optBoolean("remove") && old != null) return null;
        if (old == null && !id.matches("manual_[a-z0-9_-]{1,54}")) throw new IllegalArgumentException("记录编号无效");
        Workout w = old == null ? new Workout() : old;
        w.session = id;
        if (old == null && !id.startsWith("manual_watch_")) w.templateId = Math.max(0, change.optLong("templateId"));
        w.startedAt = change.getLong("startedAt");
        w.endedAt = change.getLong("endedAt");
        w.name = change.getString("name").trim();
        if (w.startedAt <= 0 || w.endedAt <= w.startedAt || w.endedAt > now || w.name.isEmpty() || w.name.length()>30)
            throw new IllegalArgumentException("请检查训练名称和起止时间");
        if (old == null && id.startsWith("manual_watch_") && change.has("pausedMs")) {
            long paused = change.getLong("pausedMs");
            if (paused < 0 || paused >= w.endedAt - w.startedAt)
                throw new IllegalArgumentException("手表暂停时间无效");
            w.pausedMs = paused;
        }
        JSONArray moves = change.getJSONArray("moves");
        for (int i=0;i<moves.length();i++) Templates.validateMove(moves.getJSONObject(i));
        w.editFinished(moves,change.getJSONObject("marks"),change.getJSONObject("notes"));
        return w;
    }
}
