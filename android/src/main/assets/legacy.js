'use strict';
/**
 * Names from before the project was renamed from 杠迹 (gangji) to 来硬的 (laiyingde), in the phone pages.
 *
 * This is the only page script that still spells them, and it only reads them: share codes, AI replies and
 * backups made by older versions stay importable, and settings saved by older versions move to the new keys.
 * phone.html loads it first, before any script reads a setting. The native code keeps its own list in Legacy.java.
 */
(function (root) {
  const OLD = 'GANGJI';
  const legacy = {
    // Plan and folder share codes: GANGJI-PLAN-1:, GANGJI-PLAN-2:, GANGJI-PACK-1:
    codePrefix: OLD,
    // AI replies wrapped in GANGJI-JSON … END-GANGJI
    replyStart: OLD + '-JSON',
    replyEnd: 'END-' + OLD,
    backupFormat: 'gangji-backup'
  };
  // Settings this page saved under the old names. Each moves once; a value already under the new name wins.
  const moved = { 'gangji-lang': 'laiyingde-lang', 'gangji.theme': 'laiyingde.theme',
    'gangji-report-dismissed': 'laiyingde-report-dismissed', 'gangji-fold': 'laiyingde-fold' };
  try {
    const store = root.localStorage;
    for (const [from, to] of Object.entries(moved)) {
      const value = store?.getItem(from);
      if (value == null) continue;
      if (store.getItem(to) == null) store.setItem(to, value);
      store.removeItem(from);
    }
  } catch (ignored) { /* private mode or no storage: nothing was saved under the old names */ }
  root.LaiyingdeLegacy = legacy;
  if (typeof module !== 'undefined' && module.exports) module.exports = legacy;
})(typeof window !== 'undefined' ? window : globalThis);
