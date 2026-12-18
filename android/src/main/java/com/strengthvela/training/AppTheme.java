package com.strengthvela.training;

import org.json.JSONObject;

import java.util.List;
import java.util.Map;

/**
 * Generated from themes/themes.json via scripts/sync-themes.mjs.
 * Single source of truth for native Android colors and dynamic watch palettes.
 */
final class AppTheme {
    static final String DEFAULT_ID = "light";
    static final String AUTO = "auto";

    final String id;
    final int bg;
    final int accent;
    final int rest;
    final boolean lightBars;
    private final Map<String, String> watch;

    private AppTheme(String id, int bg, int accent, int rest, boolean lightBars, Map<String, String> watch) {
        this.id = id;
        this.bg = bg;
        this.accent = accent;
        this.rest = rest;
        this.lightBars = lightBars;
        this.watch = watch;
    }

    private static Map<String, String> watch(
            String card, String cardBorder, String btn, String accent, String accentInk, String accentSoft, String accentText, String rest, String restInk, String restBg, String restText, String restTrack, String muted, String success, String danger) {
        return Map.ofEntries(
                Map.entry("card", card),
                Map.entry("cardBorder", cardBorder),
                Map.entry("btn", btn),
                Map.entry("accent", accent),
                Map.entry("accentInk", accentInk),
                Map.entry("accentSoft", accentSoft),
                Map.entry("accentText", accentText),
                Map.entry("rest", rest),
                Map.entry("restInk", restInk),
                Map.entry("restBg", restBg),
                Map.entry("restText", restText),
                Map.entry("restTrack", restTrack),
                Map.entry("muted", muted),
                Map.entry("success", success),
                Map.entry("danger", danger)
        );
    }

    private static final Map<String, AppTheme> THEMES = Map.ofEntries(
            Map.entry("light", new AppTheme("light", 0xfff2f1ee, 0xff2f5bd3, 0xff5b3fc2, true,
                    watch("#15171C", "#22252C", "#1D2027", "#7C9DFF", "#0A1430", "#1C2643", "#BCCDFF", "#A88BFF", "#180F33", "#211A38", "#D2C4FF", "#2C2349", "#9A9DA5", "#4CC38A", "#FF8A7E"))),
            Map.entry("dark", new AppTheme("dark", 0xff0e0f11, 0xff7c9dff, 0xffa88bff, false,
                    watch("#15171C", "#22252C", "#1D2027", "#7C9DFF", "#0A1430", "#1C2643", "#BCCDFF", "#A88BFF", "#180F33", "#211A38", "#D2C4FF", "#2C2349", "#9A9DA5", "#4CC38A", "#FF8A7E")))
    );

    static final List<String> ALL_IDS = List.of("light", "dark");

    static boolean isValid(String id) {
        return id != null && THEMES.containsKey(id);
    }

    static AppTheme of(String id) {
        AppTheme found = id == null ? null : THEMES.get(id);
        return found != null ? found : THEMES.get(DEFAULT_ID);
    }

    /** The saved choice: a theme id, or "auto" to follow the system. Retired theme ids read as "auto". */
    static String preference(String id) {
        return isValid(id) ? id : AUTO;
    }

    /** The theme shown for a saved choice while the system is in night mode or not. */
    static AppTheme resolve(String preference, boolean night) {
        String id = preference(preference);
        if (AUTO.equals(id)) id = night && isValid("dark") ? "dark" : (isValid("light") ? "light" : DEFAULT_ID);
        return of(id);
    }

    /** Compact OLED palette pushed to the watch so new phone themes work without reinstalling the RPK. */
    JSONObject watchPalette() {
        JSONObject out = new JSONObject();
        for (Map.Entry<String, String> entry : watch.entrySet()) {
            try { out.put(entry.getKey(), entry.getValue()); } catch (org.json.JSONException ignored) {}
        }
        return out;
    }
}
