package com.strengthvela.training;

import org.junit.Test;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;

public class ExerciseMediaTest {
    @Test public void acceptsOnlyNumberedGifsAtKnownArchivePaths() {
        assertEquals("0025.gif", ExerciseMedia.archiveGifName("media/0025.gif"));
        assertEquals("0025.gif", ExerciseMedia.archiveGifName("0025.gif"));
        assertNull(ExerciseMedia.archiveGifName("media/../0025.gif"));
        assertNull(ExerciseMedia.archiveGifName("media/other/0025.gif"));
        assertNull(ExerciseMedia.archiveGifName("media/0025.html"));
    }
}
