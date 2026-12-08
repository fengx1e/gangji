package com.strengthvela.training;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import java.util.TimeZone;
import org.junit.Test;

public final class ProgressPhotosTest {
    @Test public void exifDatesAreReadInThePhonesTimeZone() {
        TimeZone saved = TimeZone.getDefault();
        try {
            TimeZone.setDefault(TimeZone.getTimeZone("Asia/Shanghai"));
            assertEquals(1765190400000L, ProgressPhotos.exifTime("2025:12:08 18:40:00"));
            assertEquals(1765190400000L, ProgressPhotos.exifTime("2025:12:08 18:40:00+08:00"));
        } finally {
            TimeZone.setDefault(saved);
        }
    }

    @Test public void missingOrBrokenExifDatesFallBack() {
        assertEquals(0, ProgressPhotos.exifTime(null));
        assertEquals(0, ProgressPhotos.exifTime(""));
        assertEquals(0, ProgressPhotos.exifTime("    :  :     :  :  "));
        assertEquals(0, ProgressPhotos.exifTime("2025:13:40 25:61:00"));
    }

    @Test public void subsamplingKeepsTheLongEdgeAboveTheTarget() {
        assertEquals(1, ProgressPhotos.sampleSize(2000, 1500, 2560));
        assertEquals(1, ProgressPhotos.sampleSize(4000, 3000, 2560));
        assertEquals(2, ProgressPhotos.sampleSize(3000, 6000, 2560));
        assertEquals(4, ProgressPhotos.sampleSize(12000, 9000, 2560));
    }

    @Test public void idsAreTimeOrderedAndOnlyThoseReachTheDisk() {
        String id = ProgressPhotos.newId(1765190400000L);
        assertTrue(id, ProgressPhotos.validId(id));
        assertTrue(id.startsWith("p1765190400000-"));
        assertFalse(ProgressPhotos.validId("../index"));
        assertFalse(ProgressPhotos.validId("p1765190400000-abcdef/../x"));
        assertFalse(ProgressPhotos.validId(null));
    }
}
