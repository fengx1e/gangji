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
            Map.entry("warm-latte", new AppTheme("warm-latte", 0xfff3eee6, 0xff6b442a, 0xff8c5e2a, true,
                    watch("#1D1814", "#3B3027", "#28211B", "#DEC09A", "#1A120A", "#E6B26B", "#1C1204", "#2D2110", "#3D2D16", "#8BC297", "#F08C85"))),
            Map.entry("celadon-rain", new AppTheme("celadon-rain", 0xffebf1ef, 0xff265c52, 0xff2f5d73, true,
                    watch("#111E1C", "#253E3A", "#192B28", "#7EC9BA", "#061A16", "#84BED9", "#061822", "#112530", "#183442", "#74CFA6", "#F08C92"))),
            Map.entry("classic-navy", new AppTheme("classic-navy", 0xfff6f4ee, 0xff1d3b63, 0xff8f5d1e, true,
                    watch("#121A26", "#283850", "#1B2636", "#82B5F0", "#061326", "#E6B468", "#1C1204", "#2D210F", "#3D2D15", "#6EC99B", "#F28B92"))),
            Map.entry("cloud-lilac", new AppTheme("cloud-lilac", 0xfff1eff6, 0xff4f3d8a, 0xff8a4b6c, true,
                    watch("#191626", "#352E50", "#231F36", "#BCA8FF", "#120A29", "#E596BD", "#210815", "#2F1522", "#3F1D2E", "#74CFA6", "#F58CA0"))),
            Map.entry("darkroom", new AppTheme("darkroom", 0xff101012, 0xfff2f2f4, 0xffff6257, false,
                    watch("#18181B", "#323238", "#232328", "#F2F2F4", "#111113", "#FF6257", "#1A0504", "#301210", "#421916", "#B8C0C8", "#FF8C87"))),
            Map.entry("deep-lagoon", new AppTheme("deep-lagoon", 0xff0d1b22, 0xff69cbcb, 0xff8ac0f0, false,
                    watch("#0F2028", "#24414E", "#162C36", "#69CBCB", "#061C1E", "#8AC0F0", "#061726", "#112536", "#19354D", "#68D1A8", "#F796A0"))),
            Map.entry("sunset-glow", new AppTheme("sunset-glow", 0xff1c161d, 0xfff2a285, 0xfff0c47a, false,
                    watch("#1D171F", "#3E3042", "#29202C", "#F2A285", "#1F0C06", "#F0C47A", "#1E1404", "#2F2410", "#403116", "#84CCA4", "#FF99A5"))),
            Map.entry("cashmere", new AppTheme("cashmere", 0xff1b1917, 0xffd8bc8e, 0xffdc9b78, false,
                    watch("#1C1A18", "#3B3630", "#272420", "#D8BC8E", "#1A1308", "#DC9B78", "#1C0D05", "#2E1E15", "#3E291D", "#83C79E", "#F2948F")))
    );

    static final List<String> ALL_IDS = List.of("volt", "warm-latte", "celadon-rain", "classic-navy", "cloud-lilac", "darkroom", "deep-lagoon", "sunset-glow", "cashmere");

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
