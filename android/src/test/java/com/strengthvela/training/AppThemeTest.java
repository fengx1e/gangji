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

    @Test public void lightAndDarkThemesSetMatchingSystemBarFlags() {
        assertTrue(AppTheme.of("light").lightBars);
        assertFalse(AppTheme.of("dark").lightBars);
    }

    @Test public void autoFollowsSystemAndRetiredThemesFallBackToAuto() {
        assertEquals("light", AppTheme.resolve(AppTheme.AUTO, false).id);
        assertEquals("dark", AppTheme.resolve(AppTheme.AUTO, true).id);
        assertEquals("light", AppTheme.resolve("light", true).id);
        assertEquals("dark", AppTheme.resolve("dark", false).id);
        // Themes from 0.5.1 and earlier were retired; saved ids follow the system instead.
        assertEquals(AppTheme.AUTO, AppTheme.preference("volt"));
        assertEquals(AppTheme.AUTO, AppTheme.preference(null));
        assertEquals("dark", AppTheme.resolve("warm-latte", true).id);
    }
}
