package com.strengthvela.training;

import org.junit.Test;

import static org.junit.Assert.*;

public class AppThemeTest {
    private static final String[] EXPECTED_IDS = {
            "volt", "titanium", "cobalt", "emerald", "crimson", "ceramic"
    };

    @Test public void resolvesAllSixThemesAndFallsBackToVolt() {
        for (String id : EXPECTED_IDS) {
            assertTrue("expected valid theme: " + id, AppTheme.isValid(id));
            AppTheme theme = AppTheme.of(id);
            assertEquals(id, theme.id);
            assertNotEquals(0, theme.bg);
            assertNotEquals(0, theme.accent);
            assertNotEquals(0, theme.rest);
        }
        assertFalse(AppTheme.isValid(null));
        assertFalse(AppTheme.isValid(""));
        assertFalse(AppTheme.isValid("unknown-theme"));
        assertEquals(AppTheme.DEFAULT_ID, AppTheme.of(null).id);
        assertEquals(AppTheme.DEFAULT_ID, AppTheme.of("unknown-theme").id);
    }

    @Test public void onlyCeramicUsesLightSystemBars() {
        for (String id : EXPECTED_IDS) {
            assertEquals("ceramic".equals(id), AppTheme.of(id).lightBars);
        }
    }
}
