package com.strengthvela.training;

import org.json.JSONObject;

import java.util.List;
import java.util.Map;

/**
 * Generated from themes/themes.json via scripts/sync-themes.mjs.
 * Single source of truth for native Android colors and dynamic watch palettes.
 */
final class AppTheme {
    static final String DEFAULT_ID = "volt";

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
            String card, String cardBorder, String btn, String accent, String accentInk,
            String rest, String restInk, String restBg, String restTrack, String success, String danger) {
        return Map.ofEntries(
                Map.entry("card", card),
                Map.entry("cardBorder", cardBorder),
                Map.entry("btn", btn),
                Map.entry("accent", accent),
                Map.entry("accentInk", accentInk),
                Map.entry("rest", rest),
                Map.entry("restInk", restInk),
                Map.entry("restBg", restBg),
                Map.entry("restTrack", restTrack),
                Map.entry("success", success),
                Map.entry("danger", danger)
        );
    }

    private static final Map<String, AppTheme> THEMES = Map.ofEntries(
            Map.entry("volt", new AppTheme("volt", 0xff050608, 0xffc8ff2e, 0xffff9f0a, false,
                    watch("#141820", "#2B3340", "#1C212A", "#C8FF2E", "#080B08", "#FF9F0A", "#0A0C0E", "#2B1F0B", "#30220D", "#30D158", "#FF9F9D"))),
            Map.entry("titanium", new AppTheme("titanium", 0xff090b0e, 0xffff5e1a, 0xff38bdf8, false,
                    watch("#171A21", "#343A47", "#21252F", "#FF5E1A", "#0F0804", "#38BDF8", "#05131C", "#0B2433", "#113042", "#34D399", "#FF8A8A"))),
            Map.entry("cobalt", new AppTheme("cobalt", 0xff060912, 0xff4f9cff, 0xfff59e0b, false,
                    watch("#101626", "#283759", "#182138", "#4F9CFF", "#040C18", "#F59E0B", "#120C02", "#2B1E07", "#33240B", "#34D399", "#FF8FA3"))),
            Map.entry("emerald", new AppTheme("emerald", 0xff050a08, 0xff34d399, 0xfffb923c, false,
                    watch("#0F1915", "#233D32", "#162620", "#34D399", "#04120D", "#FB923C", "#160B02", "#2C190B", "#36200E", "#4ADE80", "#FF9A9A"))),
            Map.entry("crimson", new AppTheme("crimson", 0xff080607, 0xffff3b5c, 0xffffb020, false,
                    watch("#161113", "#3A252C", "#22191D", "#FF3B5C", "#120407", "#FFB020", "#140D02", "#2E2007", "#38270A", "#34D399", "#FFA8B6"))),
            Map.entry("ceramic", new AppTheme("ceramic", 0xfff4f5f7, 0xff0958d9, 0xffc2410c, true,
                    watch("#121722", "#2C3A56", "#1B2232", "#5CA0FF", "#061224", "#FF7A1A", "#140A02", "#2E1807", "#3A1F0A", "#34D399", "#FF8A8A")))
    );

    static final List<String> ALL_IDS = List.of("volt", "titanium", "cobalt", "emerald", "crimson", "ceramic");

    static boolean isValid(String id) {
        return id != null && THEMES.containsKey(id);
    }

    static AppTheme of(String id) {
        AppTheme found = id == null ? null : THEMES.get(id);
        return found != null ? found : THEMES.get(DEFAULT_ID);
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
