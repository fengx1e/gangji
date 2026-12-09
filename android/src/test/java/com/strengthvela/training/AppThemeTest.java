package com.strengthvela.training;

import org.json.JSONObject;
import org.junit.Test;

import static org.junit.Assert.*;

public class AppThemeTest {
    private static final String[] WATCH_KEYS = {
            "card", "cardBorder", "btn", "accent", "accentInk",
            "rest", "restInk", "restBg", "restTrack", "success", "danger"
    };

    @Test public void resolvesAllRegisteredThemesAndFallsBackToDefault() {
        assertFalse(AppTheme.ALL_IDS.isEmpty());
        assertTrue(AppTheme.ALL_IDS.contains(AppTheme.DEFAULT_ID));
        for (String id : AppTheme.ALL_IDS) {
            assertTrue("expected valid theme: " + id, AppTheme.isValid(id));
            AppTheme theme = AppTheme.of(id);
            assertEquals(id, theme.id);
            assertNotEquals(0, theme.bg);
            assertNotEquals(0, theme.accent);
            assertNotEquals(0, theme.rest);
            JSONObject watch = theme.watchPalette();
            for (String key : WATCH_KEYS) {
                String hex = watch.optString(key);
                assertTrue(id + ".watch." + key + " invalid: " + hex, hex.matches("#[0-9A-Fa-f]{6}"));
            }
        }
        assertFalse(AppTheme.isValid(null));
        assertFalse(AppTheme.isValid(""));
        assertFalse(AppTheme.isValid("unknown-theme"));
        assertEquals(AppTheme.DEFAULT_ID, AppTheme.of(null).id);
        assertEquals(AppTheme.DEFAULT_ID, AppTheme.of("unknown-theme").id);
    }

    @Test public void ceramicUsesLightSystemBarsAndVoltUsesDarkSystemBars() {
        assertTrue(AppTheme.of("ceramic").lightBars);
        assertFalse(AppTheme.of(AppTheme.DEFAULT_ID).lightBars);
    }
}
