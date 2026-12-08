package com.strengthvela.training;

import java.util.Map;

/** Single source of truth for native Android colors (bars, WebView, notifications, Live Update). */
final class AppTheme {
    static final String DEFAULT_ID = "volt";

    final String id;
    final int bg;
    final int accent;
    final int rest;
    final boolean lightBars;

    private AppTheme(String id, int bg, int accent, int rest, boolean lightBars) {
        this.id = id;
        this.bg = bg;
        this.accent = accent;
        this.rest = rest;
        this.lightBars = lightBars;
    }

    private static final Map<String, AppTheme> THEMES = Map.of(
            "volt", new AppTheme("volt", 0xff050608, 0xffc8ff2e, 0xffff9f0a, false),
            "titanium", new AppTheme("titanium", 0xff090b0e, 0xffff5e1a, 0xff38bdf8, false),
            "cobalt", new AppTheme("cobalt", 0xff060912, 0xff4f9cff, 0xfff59e0b, false),
            "emerald", new AppTheme("emerald", 0xff050a08, 0xff34d399, 0xfffb923c, false),
            "crimson", new AppTheme("crimson", 0xff080607, 0xffff3b5c, 0xffffb020, false),
            "ceramic", new AppTheme("ceramic", 0xfff4f5f7, 0xff0a66ff, 0xffff6b00, true)
    );

    static boolean isValid(String id) {
        return id != null && THEMES.containsKey(id);
    }

    static AppTheme of(String id) {
        AppTheme found = id == null ? null : THEMES.get(id);
        return found != null ? found : THEMES.get(DEFAULT_ID);
    }
}
