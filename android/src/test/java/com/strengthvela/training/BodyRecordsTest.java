package com.strengthvela.training;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertThrows;

import org.json.JSONArray;
import org.json.JSONObject;
import org.junit.Test;

public class BodyRecordsTest {
    private static JSONObject values(Object... pairs) { return Wire.object(pairs); }

    @Test public void todayMergesWithoutWipingFieldsThatWereNotSent() throws Exception {
        JSONArray history = BodyRecords.upsert(new JSONArray(), "2026-12-06", values("height", 175, "weight", 70.24, "bodyFat", 15));
        history = BodyRecords.upsert(history, "2026-12-06", values("height", 175, "weight", 69.8));
        assertEquals(1, history.length());
        JSONObject entry = history.getJSONObject(0);
        assertEquals(69.8, entry.getDouble("weight"), 0.001);
        assertEquals(15, entry.getDouble("bodyFat"), 0.001);
    }

    @Test public void editingChangesOneDayAndClearingAValueRemovesIt() throws Exception {
        JSONArray history = BodyRecords.upsert(new JSONArray(), "2026-12-01", values("weight", 71, "chest", 96));
        history = BodyRecords.upsert(history, "2026-12-06", values("weight", 70));
        history = BodyRecords.edit(history, "2026-12-01", values("weight", 70.6, "chest", 0));
        JSONObject first = history.getJSONObject(BodyRecords.find(history, "2026-12-01"));
        assertEquals(70.6, first.getDouble("weight"), 0.001);
        assertFalse(first.has("chest"));
        assertEquals(70, BodyRecords.latest(history).getDouble("weight"), 0.001);
    }

    @Test public void clearingEveryValueOrDeletingDropsTheDay() throws Exception {
        JSONArray history = BodyRecords.upsert(new JSONArray(), "2026-12-01", values("weight", 71));
        history = BodyRecords.upsert(history, "2026-12-02", values("weight", 70.5));
        history = BodyRecords.edit(history, "2026-12-02", values("weight", 0));
        assertEquals(1, history.length());
        history = BodyRecords.remove(history, "2026-12-01");
        assertEquals(0, history.length());
        assertNull(BodyRecords.latest(history));
        assertThrows(IllegalArgumentException.class, () -> BodyRecords.edit(new JSONArray(), "2026-12-01", values("weight", 70)));
    }

    @Test public void valuesOutsideTheirRangeAreRejected() {
        assertThrows(IllegalArgumentException.class, () -> BodyRecords.upsert(new JSONArray(), "2026-12-06", values("height", 20)));
        assertThrows(IllegalArgumentException.class, () -> BodyRecords.upsert(new JSONArray(), "2026-12-06", values("bodyFat", 120)));
    }

    @Test public void fieldsKeepCatalogOrderAndDropBaseOrUnknownKeys() throws Exception {
        JSONArray fields = BodyRecords.fields(new JSONArray("[\"chest\",\"weight\",\"nope\",\"bodyFat\"]"));
        assertEquals("[\"bodyFat\",\"chest\"]", fields.toString());
        JSONArray history = BodyRecords.upsert(new JSONArray(), "2026-12-06", values("weight", 70, "skeletalMuscle", 31.2));
        assertEquals("[\"skeletalMuscle\"]", BodyRecords.recordedFields(history).toString());
    }
}
