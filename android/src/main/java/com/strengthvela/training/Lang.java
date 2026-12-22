package com.strengthvela.training;

import android.content.Context;
import org.json.JSONException;
import org.json.JSONObject;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Toasts, notifications and widgets in the language the user chose (personal tools key lang: zh, en or auto).
 * Same table (assets/i18n-en.js) and the same lookup as the page's i18n.js: whole text with numbers as #, then keys
 * whose # stands for any text, then pieces around separators, then around spaces. Untranslated text stays Chinese.
 */
final class Lang {
    private static final Pattern CJK = Pattern.compile("[\\u3400-\\u9fff]");
    private static final Pattern NUM = Pattern.compile("\\d+(?:\\.\\d+)?");
    private static final Pattern SPLIT = Pattern.compile("(\\s·\\s|\\s*\\n\\s*|[：；。，、！？]|\\s/\\s|\\s→\\s|\\s›|‹\\s)");
    private static final Pattern BRACKETS = Pattern.compile("([（）「」《》])");
    private static final Map<String, String> PUNCT = Map.ofEntries(Map.entry("：", ": "), Map.entry("；", "; "),
            Map.entry("。", ". "), Map.entry("，", ", "), Map.entry("、", ", "), Map.entry("（", " ("), Map.entry("）", ")"),
            Map.entry("！", "! "), Map.entry("？", "? "), Map.entry("「", "\""), Map.entry("」", "\""), Map.entry("《", "\""), Map.entry("》", "\""));
    private static Map<String, String> table;
    private static Lang cached;

    private final boolean english;
    private final Map<String, String> exact;
    private List<Object[]> wild;

    Lang(boolean english, Map<String, String> exact) { this.english = english; this.exact = exact; }

    static synchronized Lang of(Context context) {
        if (cached != null) return cached;
        String choice = new PersonalData(context).tools().optString("lang", "zh");
        boolean en = "en".equals(choice) || "auto".equals(choice) && !Locale.getDefault().getLanguage().equals("zh");
        cached = new Lang(en, en ? load(context) : Map.of());
        return cached;
    }

    static synchronized void reset() { cached = null; }

    private static synchronized Map<String, String> load(Context context) {
        if (table != null) return table;
        try (InputStream in = context.getAssets().open("i18n-en.js")) {
            java.io.ByteArrayOutputStream bytes = new java.io.ByteArrayOutputStream();
            byte[] chunk = new byte[16384];
            for (int n; (n = in.read(chunk)) > 0; ) bytes.write(chunk, 0, n);
            table = parse(bytes.toString(StandardCharsets.UTF_8.name()));
        } catch (IOException | JSONException broken) { table = Map.of(); }
        return table;
    }

    /** The first object literal, `window.LAIYINGDE_EN = {...};`; the skip list after it is not needed here. */
    static Map<String, String> parse(String js) throws JSONException {
        JSONObject o = new JSONObject(new org.json.JSONTokener(js.substring(js.indexOf('{'))));
        Map<String, String> out = new LinkedHashMap<>();
        for (Iterator<String> keys = o.keys(); keys.hasNext(); ) { String k = keys.next(); out.put(k, o.getString(k)); }
        return out;
    }

    /** A built notification in the chosen language: title, texts and action labels. */
    static android.app.Notification localize(Context context, android.app.Notification n) {
        Lang lang = of(context);
        if (!lang.english) return n;
        for (String key : new String[]{android.app.Notification.EXTRA_TITLE, android.app.Notification.EXTRA_TEXT,
                android.app.Notification.EXTRA_SUB_TEXT, android.app.Notification.EXTRA_BIG_TEXT}) {
            CharSequence v = n.extras.getCharSequence(key);
            if (v != null) n.extras.putCharSequence(key, lang.t(v.toString()));
        }
        if (n.actions != null) for (android.app.Notification.Action a : n.actions) if (a.title != null) a.title = lang.t(a.title.toString());
        return n;
    }

    String t(String text) {
        if (!english || text == null || !CJK.matcher(text).find()) return text;
        String s = text.trim();
        int lead = text.indexOf(s);
        String out = whole(s);
        if (out == null) out = wildcard(s);
        if (out == null) out = pieces(s, SPLIT);
        if (out == null) out = pieces(s, BRACKETS);
        if (out == null) out = pieces(s, Pattern.compile("( )"));
        if (out == null) out = s;
        return text.substring(0, lead) + out + text.substring(lead + s.length());
    }

    private static String fill(String value, List<String> args) {
        StringBuilder b = new StringBuilder();
        int next = 0;
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            if (c != '#') { b.append(c); continue; }
            if (i + 1 < value.length() && Character.isDigit(value.charAt(i + 1))) {
                int at = value.charAt(++i) - '1';
                if (at >= 0 && at < args.size()) b.append(args.get(at));
            } else if (next < args.size()) b.append(args.get(next++));
        }
        return b.toString();
    }

    private String whole(String s) {
        if (!s.contains("#") && exact.containsKey(s)) return exact.get(s);
        List<String> nums = new ArrayList<>();
        Matcher m = NUM.matcher(s);
        while (m.find()) nums.add(m.group());
        String v = exact.get(NUM.matcher(s).replaceAll("#"));
        return v == null ? null : fill(v, nums);
    }

    private String wildcard(String s) {
        if (wild == null) {
            wild = new ArrayList<>();
            for (Map.Entry<String, String> e : exact.entrySet()) {
                String k = e.getKey();
                if (!k.contains("#") || !CJK.matcher(k).find()) continue;
                String[] parts = k.split("#", -1);
                String lit = "";
                for (String p : parts) if (p.length() > lit.length()) lit = p;
                if (k.replaceAll("[^\\u3400-\\u9fff]", "").length() < 2) continue;
                StringBuilder re = new StringBuilder("^");
                for (int i = 0; i < parts.length; i++) re.append(i == 0 ? "" : "(.+?)").append(Pattern.quote(parts[i]));
                wild.add(new Object[]{lit, e.getValue(), Pattern.compile(re.append('$').toString())});
            }
            wild.sort((a, b) -> ((String) b[0]).length() - ((String) a[0]).length());
        }
        for (Object[] w : wild) {
            if (!s.contains((String) w[0])) continue;
            Matcher m = ((Pattern) w[2]).matcher(s);
            if (!m.matches()) continue;
            List<String> args = new ArrayList<>();
            for (int i = 1; i <= m.groupCount(); i++) args.add(CJK.matcher(m.group(i)).find() ? t(m.group(i)) : m.group(i));
            return fill((String) w[1], args);
        }
        return null;
    }

    private String pieces(String s, Pattern re) {
        Matcher m = re.matcher(s);
        StringBuilder out = new StringBuilder();
        int at = 0;
        boolean changed = false, split = false;
        while (m.find()) {
            split = true;
            String part = s.substring(at, m.start());
            String v = t(part);
            changed |= !v.equals(part);
            out.append(v);
            String sep = m.group(1);
            out.append(PUNCT.getOrDefault(sep.trim(), sep.contains("\n") ? "\n" : sep));
            at = m.end();
        }
        if (!split) return null;
        String rest = s.substring(at), v = t(rest);
        changed |= !v.equals(rest);
        out.append(v);
        return changed ? out.toString().replaceAll(" {2,}", " ").replaceAll(" ([,.;:!?)])", "$1") : null;
    }
}
