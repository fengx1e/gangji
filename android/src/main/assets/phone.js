'use strict';

(function () {
  const LIST = window.EXERCISE_LIST || [];
  const LEGACY = window.LEGACY_EXERCISE_KEYS || {};
  const BY_KEY = Object.create(null);
  const bundledMotions = new Set(window.LaiyingdeMotions || JSON.parse(window.Strength?.motions?.() || '[]'));
  let customMedia = {};
  /** The custom exercise whose picture or clip the phone is converting and saving, or ''. */
  let customMediaBusy = '';
  const CUSTOM_MEDIA = 'https://appassets.androidplatform.net/custom-media/';
  for (let i = 0; i < LIST.length; i++) BY_KEY[LIST[i].k] = LIST[i];
  // Old exercises no longer in the catalog: history that uses them still shows, but the picker leaves them out.
  for (const ex of window.RETIRED_EXERCISES || []) if (!BY_KEY[ex.k]) BY_KEY[ex.k] = ex;

  const PARTS = ['全部', '胸部', '背部', '下肢', '肩部', '手臂', '核心', '有氧'];
  const EQUIPS = ['杠铃', '哑铃', '绳索', '固定器械', '自重', '其他'];
  const LOG_OPTIONS = [
    { log: 'weight_reps', load: 'total', label: '负重 × 次数' },
    { log: 'bw_reps', load: 'added', label: '自重 + 负重' },
    { log: 'assisted_reps', load: 'assist', label: '辅助配重' },
    { log: 'reps', load: 'none', label: '仅次数' },
    { log: 'time', load: 'none', label: '纯计时' },
    { log: 'weight_time', load: 'total', label: '负重计时' },
    { log: 'distance_time', load: 'none', label: '距离 + 时长' },
    { log: 'weight_distance', load: 'total', label: '负重距离' }
  ];
  const LOG_LABELS = Object.fromEntries(LOG_OPTIONS.map(o => [o.log, o.label]));
  const PAGE_SIZE = 40;
  // New workouts and plans start with this rest; each plan and workout can change its own.
  const DEFAULT_REST = 120;
  const REST_CHOICES = [0, 60, 90, 120, 150];
  // Height and weight are always recorded; the rest are optional fields the user switches on.
  const BODY_METRICS = {
    height: { label: '身高', unit: 'cm', min: 50, max: 260 },
    weight: { label: '体重', unit: 'kg', min: 15, max: 500 },
    bodyFat: { label: '体脂率', unit: '%', changeUnit: '百分点', min: 0.1, max: 100 },
    skeletalMuscle: { label: '骨骼肌', unit: 'kg', min: 0.1, max: 300 },
    chest: { label: '胸围', unit: 'cm', min: 20, max: 300 },
    waist: { label: '腰围', unit: 'cm', min: 20, max: 300 },
    hip: { label: '臀围', unit: 'cm', min: 20, max: 300 },
    arm: { label: '臂围', unit: 'cm', min: 5, max: 150 },
    thigh: { label: '大腿围', unit: 'cm', min: 10, max: 200 }
  };
  const BASE_METRICS = ['height', 'weight'];
  const WATCH_VERSION = '0.5.0';
  const WATCH_DEVICES = '小米手表 S4 · Redmi Watch 6 · 手环 Pro / 标准版（通用单包）';
  const GYMS = window.GangjiGyms;
  const demos = window.GangjiMotionVariants.create(bundledMotions, window.GangjiGymIndex);
  document.addEventListener('error', demos.recover, true);
  const THEMES = window.GangjiThemes;
  const INS = window.GangjiInsights;
  const PHOTOS = window.GangjiPhotos;
  const SHARE = window.GangjiShare;
  const STATS = window.GangjiStats;
  const T = window.GangjiTools;
  const MUSCLES = window.GangjiMuscles;
  // Lists show the roles on one line. The detail sheet keeps the full labels, focus included.
  function muscleLabels(ex) { return MUSCLES.line(ex, esc); }
  function muscleDetail(ex) { return MUSCLES.html(ex, esc); }

  // The user's own exercises, shaped like catalog entries so lists, details and pickers treat them alike.
  let CUSTOM = Object.create(null);
  let customList = [];
  function syncCustom(list) {
    customList = (Array.isArray(list) ? list : []).filter(c => c && c.k && c.n).map(c => {
      const lt = c.log || c.lt || '';
      const sd = c.sides || c.sd || '';
      const ld = c.load || c.ld || '';
      const defW = (lt === 'bw_reps' || lt === 'reps' || lt === 'time' || lt === 'distance_time') ? 0
        : (lt === 'assisted_reps' ? 200 : (c.e === '自重' ? 0 : 200));
      const defR = (lt === 'weight_distance') ? 0
        : (lt === 'distance_time' ? 1200 : (lt === 'time' || lt === 'weight_time' ? 45 : (lt === 'bw_reps' || lt === 'reps' ? 15 : 10)));
      const entry = {
        k: c.k, n: c.n, en: '', p: c.p, e: c.e, t: '自定义动作', assigned:true, m: MUSCLES.weights(ui.model.personal?.tools?.muscles?.[c.k]), f: '', w: defW, r: defR, s: [], custom: true
      };
      if (lt && lt !== 'weight_reps') entry.lt = lt;
      if (sd && sd !== 'both') entry.sd = sd;
      if (ld && ld !== 'total') entry.ld = ld;
      return entry;
    });
    CUSTOM = Object.create(null);
    for (const ex of customList) CUSTOM[ex.k] = ex;
    if (STATS && STATS.setCustom) STATS.setCustom(customList);
  }

  const bodyEl = document.getElementById('body');
  const restBarEl = document.getElementById('rest-bar');
  const miniBarEl = document.getElementById('mini-bar');
  const tabBarEl = document.getElementById('tab-bar');
  const overlayEl = document.getElementById('overlay');

  const todayDate = new Date();
  const todayStr = dateKey(todayDate);

  const ui = {
    model: { workout: null, templates: [], history: [], status: '等待连接', online: false, hasNode: false, logs: [], personal: {} },
    tab: 'train',
    mode: 'tabs', // tabs | active | editor
    fold: loadFold(),
    libPart: '全部',
    libQuery: '',
    libLimit: PAGE_SIZE,
    bodyMetric: 'weight',
    profilePage: null, // null | measurements | about | diagnostics | photos | cloud
    allMeasurements: false,
    measureReturn: null,
    calYear: todayDate.getFullYear(),
    calMonth: todayDate.getMonth() + 1,
    selDate: todayStr,
    draft: null,
    draftOrigin: '',
    overlay: null,
    timer: null, // { rowId, mode: 'up'|'down', running, startedAt, elapsedMs, targetSec, alerted }
    timeWeightOn: {},
    booted: false,
    lastRev: -1
  };

  // Fold state of exercise cards, per workout. A finished exercise folds itself; the user's own
  // fold/unfold wins and survives app switches and WebView reloads.
  function loadFold() {
    try {
      const saved = JSON.parse(localStorage.getItem(window.GangjiExperience?.foldKey || 'gangji-fold') || 'null');
      if (saved && typeof saved.session === 'string' && saved.open && saved.closed) return saved;
    } catch (ignored) {}
    return { session: '', open: {}, closed: {} };
  }
  function saveFold() { if(T.rehearsal)return; try { localStorage.setItem(window.GangjiExperience?.foldKey || 'gangji-fold', JSON.stringify(ui.fold)); } catch (ignored) {} }
  function foldFor(w) {
    if (ui.fold.session !== w.session) { ui.fold = { session: w.session, open: {}, closed: {} }; saveFold(); }
    return ui.fold;
  }
  function foldKey(g, gi) { return gi + ':' + g.key; }
  function isFolded(w, g, gi) {
    const fold = foldFor(w), k = foldKey(g, gi);
    if (fold.closed[k]) return true;
    if (fold.open[k]) return false;
    return g.sets.length > 0 && g.sets.every(s => s[3] === 1);
  }

  function draftDirty() { return !!ui.draft && JSON.stringify(ui.draft) !== ui.draftOrigin; }
  function openDraft(draft) {
    ui.draft = draft;
    ui.draftOrigin = JSON.stringify(draft);
    ui.mode = 'editor';
    ui.overlay = null;
    render();
  }
  function leaveEditor() {
    ui.draft = null;
    ui.draftOrigin = '';
    ui.mode = 'tabs';
    ui.overlay = ui.pendingShare || null;
    ui.pendingShare = null;
    render();
  }
  function requestLeaveEditor() {
    if (draftDirty()) { ui.overlay = { type: 'leaveDraft' }; renderOverlay(); }
    else leaveEditor();
  }

  function bridgeSend(action, data) {
    if(T.rehearsal && !(action==='preference' && data?.key==='tutorial'))return T.rehearsal.send(action,data);
    const payload = Object.assign({ action }, data || {});
    if (window.Strength && typeof window.Strength.send === 'function') {
      window.Strength.send(JSON.stringify(payload));
    }
  }

  function defaultRest() { return DEFAULT_REST; }
  function currentTheme() { return THEMES ? THEMES.normalize(ui.model.personal?.theme) : 'auto'; }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[c]));
  }

  function dateKey(d) {
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }

  function kg(tenths) {
    if (!tenths) return '0';
    const n = tenths / 10;
    return Number.isInteger(n) ? String(n) : n.toFixed(1);
  }

  function formatDur(ms) {
    const s = Math.max(0, Math.floor(ms / 1000));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const sec = s % 60;
    if (h > 0) return h + ':' + String(m).padStart(2, '0') + ':' + String(sec).padStart(2, '0');
    return String(m).padStart(2, '0') + ':' + String(sec).padStart(2, '0');
  }

  function formatSec(sec) {
    const s = Math.max(0, Math.round(sec || 0));
    const h = Math.floor(s / 3600);
    const m = Math.floor((s % 3600) / 60);
    const r = s % 60;
    if (h > 0) return h + ':' + String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0');
    return String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0');
  }

  function formatDist(meters) {
    const m = Math.max(0, Math.round(meters || 0));
    if (m >= 1000) {
      const km = m / 1000;
      const text = Number.isInteger(km) ? String(km) : km.toFixed(km < 10 ? 2 : 1).replace(/\.?0+$/, '');
      return text + ' km';
    }
    return m + ' m';
  }

  function formatPace(secPerKm) {
    const p = Math.round(secPerKm || 0);
    if (!(p > 0)) return '';
    return Math.floor(p / 60) + "'" + String(p % 60).padStart(2, '0') + '"/km';
  }

  function moveMeta(g) {
    if (STATS && STATS.groupMeta) return STATS.groupMeta(g);
    return { log: (g && g.log) || 'weight_reps', sides: (g && g.sides) || 'both', load: (g && g.load) || 'total' };
  }

  function exercisePref(key) {
    const prefs = ui.model.personal && ui.model.personal.exercisePrefs;
    return (prefs && key && prefs[STATS.storedKey(prefs, key)]) || {};
  }

  function defaultMetaFor(ex) {
    const log = (ex && (ex.lt || ex.log)) || 'weight_reps';
    const sides = (ex && (ex.sd || ex.sides)) || 'both';
    let load = (ex && (ex.ld || ex.load)) || 'total';
    const pref = ex ? exercisePref(ex.k) : {};
    if (pref.load && (pref.load === 'per_hand' || pref.load === 'total' || pref.load === 'one') &&
        (log === 'weight_reps' || log === 'weight_time' || log === 'weight_distance')) {
      load = pref.load;
    }
    return { log, sides, load };
  }

  function isSplitGroup(w, g) {
    const marks = (w && w.marks) || {};
    return (g && g.sets || []).some(s => {
      const side = (marks[s[0]] || {}).side;
      return side === 'L' || side === 'R';
    });
  }

  function canToggleLoad(ex, meta) {
    if (meta.log !== 'weight_reps' && meta.log !== 'weight_time' && meta.log !== 'weight_distance') return false;
    if (meta.load === 'per_hand' || meta.load === 'one') return true;
    if (ex && (ex.ld === 'per_hand' || ex.ld === 'one' || ex.e === '哑铃' || ex.e === '绳索' || ex.e === '固定器械')) return true;
    return false;
  }

  function attachMeta(obj, meta) {
    if (!meta) return obj;
    if (meta.log && meta.log !== 'weight_reps') obj.log = meta.log;
    if (meta.sides && meta.sides !== 'both') obj.sides = meta.sides;
    if (meta.load && meta.load !== 'total') obj.load = meta.load;
    return obj;
  }

  function defaultValuesFor(ex, meta) {
    const log = meta.log;
    const weight = (log === 'bw_reps' || log === 'reps' || log === 'time' || log === 'distance_time') ? 0
      : (log === 'assisted_reps' ? (ex && ex.w > 0 ? ex.w : 200) : (ex && ex.w != null ? ex.w : 200));
    const reps = log === 'weight_distance' ? 0
      : (log === 'distance_time' ? (ex && ex.r >= 60 ? ex.r : 1200)
        : (log === 'time' || log === 'weight_time' ? (ex && ex.r >= 5 ? ex.r : 45)
          : (ex && ex.r > 0 ? ex.r : (log === 'bw_reps' || log === 'reps' ? 15 : 10))));
    const distance = log === 'distance_time' ? 3000 : (log === 'weight_distance' ? 40 : 0);
    return { weight, reps, distance };
  }

  function isTimedLog(log) { return log === 'time' || log === 'weight_time' || log === 'distance_time'; }
  function supportsWarmup(log) {
    return log === 'weight_reps' || log === 'bw_reps' || log === 'assisted_reps' || log === 'weight_time' || log === 'weight_distance';
  }
  function fieldsForLog(log, showTimeWeight) {
    if (log === 'reps') return ['reps'];
    if (log === 'time') return showTimeWeight ? ['weight', 'time'] : ['time'];
    if (log === 'weight_time') return ['weight', 'time'];
    if (log === 'distance_time') return ['distance', 'time'];
    if (log === 'weight_distance') return ['weight', 'distance'];
    return ['weight', 'reps'];
  }

  function formatSetBrief(meta, wTenths, col2, distMeters, side) {
    const log = meta.log || 'weight_reps';
    const prefix = side ? (side === 'L' ? '左 ' : '右 ') : '';
    if (log === 'bw_reps') return prefix + (wTenths > 0 ? '+' + kg(wTenths) + ' kg × ' : '自重 × ') + col2;
    if (log === 'assisted_reps') return prefix + (wTenths > 0 ? '−' + kg(wTenths) + ' kg × ' : '自重 × ') + col2;
    if (log === 'reps') return prefix + col2 + ' 次';
    if (log === 'time') return prefix + (wTenths > 0 ? '+' + kg(wTenths) + ' kg · ' : '') + formatSec(col2);
    if (log === 'weight_time') return prefix + (wTenths > 0 ? kg(wTenths) + ' kg · ' : '') + formatSec(col2);
    if (log === 'distance_time') return prefix + (distMeters > 0 ? formatDist(distMeters) + ' · ' : '') + formatSec(col2);
    if (log === 'weight_distance') return prefix + (wTenths > 0 ? kg(wTenths) + ' kg · ' : '') + formatDist(distMeters);
    return prefix + kg(wTenths) + '×' + col2;
  }

  function timerElapsedMs(t) {
    if (!t) return 0;
    return t.elapsedMs + (t.running ? Math.max(0, Date.now() - t.startedAt) : 0);
  }
  function timerCurrentSec(t) {
    if (!t) return 0;
    const elapsedSec = Math.floor(timerElapsedMs(t) / 1000);
    return t.mode === 'down' ? Math.max(0, t.targetSec - elapsedSec) : Math.min(86400, elapsedSec);
  }
  function parseTimeText(raw) {
    const s = String(raw || '').trim();
    if (!s) return 0;
    if (s.includes(':')) {
      const parts = s.split(':').map(p => parseInt(p, 10) || 0);
      if (parts.length === 2) return Math.max(0, Math.min(86400, parts[0] * 60 + parts[1]));
      if (parts.length >= 3) return Math.max(0, Math.min(86400, parts[0] * 3600 + parts[1] * 60 + parts[2]));
    }
    const n = parseInt(s, 10);
    return Number.isNaN(n) ? null : Math.max(0, Math.min(86400, n));
  }
  function parseDistMeters(raw, unit) {
    const n = parseFloat(String(raw || '').trim());
    if (Number.isNaN(n)) return null;
    const m = unit === 'km' ? Math.round(n * 1000) : Math.round(n);
    return Math.max(0, Math.min(500000, m));
  }
  function distInputText(meters, unit) {
    const m = Math.max(0, Math.round(meters || 0));
    if (unit === 'km') {
      const km = m / 1000;
      return Number.isInteger(km) ? String(km) : km.toFixed(2).replace(/\.?0+$/, '');
    }
    return String(m);
  }

  function compactVol(v) {
    if (v >= 10000) return (v / 1000).toFixed(1) + 't';
    if (v >= 1000) return (v / 1000).toFixed(1) + 'k';
    return Math.round(v) + 'kg';
  }

  // A distance, timed or unweighted workout has no meaningful tonnage.
  function trainingMetric(records) {
    const kg=records.reduce((sum,w)=>sum+calcVolume(w),0);
    if (kg) return {label:'容量',value:kg+' kg',short:compactVol(kg)};
    let meters=0,seconds=0,reps=0;
    for(const w of records)for(const s of STATS.working(w)){
      if(s.log.includes('distance'))meters+=s.distance;
      if(s.log.includes('time'))seconds+=s.reps;
      else if(s.log!=='weight_distance')reps+=s.reps;
    }
    if(meters)return {label:'距离',value:formatDist(meters),short:formatDist(meters).replace(' ','')};
    if(seconds)return {label:'计时',value:formatSec(seconds),short:seconds>=60?Math.round(seconds/60)+'分':seconds+'秒'};
    if(reps)return {label:'次数',value:reps+' 次',short:reps+'次'};
    return {label:'容量',value:'0 kg',short:'—'};
  }

  function shortPlan(name) {
    if (!name) return '训练';
    const head = String(name).split('·')[0].trim();
    return head.replace(/分化|强化|训练/g, '').slice(0, 3) || head.slice(0, 3);
  }

  function resolveEx(key) {
    if (!key) return null;
    return BY_KEY[key] || CUSTOM[key] || (LEGACY[key] ? BY_KEY[LEGACY[key]] : null);
  }

  function gifHtml(key, sizeClass) {
    const ex = resolveEx(key);
    const own = ex && ex.custom ? customMedia[ex.k] : null;
    if (own) return customMediaHtml(own, ex.n, sizeClass);
    const url = ex && !ex.custom && demos.has(ex.k)
      ? demos.source(ex.k, demos.select(ex.k, GYMS.current(ui.model?.personal))) : '';
    if (!url) {
      return '<div class="gif-box gif-empty ' + sizeClass + '">' + (ex && ex.custom ? '<span>自定义</span>' : '—') + '</div>';
    }
    return '<div class="gif-box ' + sizeClass + '"><img src="' + esc(url) + '" data-motion="' + esc(ex.k) +
      '" alt="' + esc(ex.n) + '" loading="lazy"></div>';
  }

  function customStage(ex) {
    const has = !!customMedia[ex.k];
    if (customMediaBusy === ex.k) {
      return '<div class="detail-stage"><div class="gif-box gif-lg gif-empty media-busy"><span class="media-spinner"></span>' +
        '<span>正在处理…</span><small>视频会统一转成 MP4，可能要几十秒</small></div></div>';
    }
    return '<div class="detail-stage">' +
      (has ? gifHtml(ex.k, 'gif-lg')
        : '<button type="button" class="gif-box gif-lg gif-empty media-add" data-act="customMediaOpen" data-key="' + esc(ex.k) + '">' +
          '<b>＋</b><span>添加图片、动图或视频</span><small>相册选择 · 拍照 · 录像</small></button>') +
      (has ? '<button type="button" class="btn btn-sm" data-act="customMediaOpen" data-key="' + esc(ex.k) + '">更换演示</button>' : '') +
    '</div>';
  }

  /** A custom exercise's own picture or clip. Clips loop like the catalog's GIFs: the 720 px one in the detail view,
   *  the 360 px copy in lists (only while on screen). Clips kept unconverted show their poster in lists. */
  function customMediaHtml(media, name, sizeClass) {
    const src = CUSTOM_MEDIA + media.file;
    if (media.type !== 'video') {
      return '<div class="gif-box ' + sizeClass + '"><img src="' + esc(src) + '" alt="' + esc(name) + '" loading="lazy"></div>';
    }
    const poster = media.poster ? CUSTOM_MEDIA + media.poster : '';
    if (sizeClass === 'gif-lg') {
      return '<div class="gif-box media-clip ' + sizeClass + '" data-act="mediaToggle" data-state="加载中"><video src="' + esc(src) + '"' +
        (poster ? ' poster="' + esc(poster) + '"' : '') +
        ' autoplay loop muted playsinline disableremoteplayback preload="auto" aria-label="' + esc(name) + '"></video>' +
        '<span class="media-play" aria-hidden="true"></span></div>';
    }
    if (media.small) {
      return '<div class="gif-box ' + sizeClass + '"><video class="clip-thumb" src="' + esc(CUSTOM_MEDIA + media.small) + '"' +
        (poster ? ' poster="' + esc(poster) + '"' : '') + ' loop muted playsinline disableremoteplayback preload="none" aria-label="' + esc(name) + '"></video></div>';
    }
    return '<div class="gif-box media-video ' + sizeClass + '">' +
      (poster ? '<img src="' + esc(poster) + '" alt="' + esc(name) + '" loading="lazy">'
        : '<video src="' + esc(src) + '#t=0.1" muted playsinline preload="metadata"></video>') + '</div>';
  }

  function isActive() {
    return !!(ui.model.workout && ui.model.workout.session && !ui.model.workout.endedAt);
  }

  function completedGroups(w) {
    if (!w) return [];
    const all = (w.kept || []).concat(w.moves || []);
    return all.map(g => {
      const out = { key: g.key, name: g.name, sets: (g.sets || []).filter(s => s[3] === 1) };
      return attachMeta(out, moveMeta(g));
    }).filter(g => g.sets.length > 0);
  }

  function volText(kg) { return kg >= 10000 ? (kg / 1000).toFixed(1) + ' t' : Math.round(kg).toLocaleString('en-US') + ' kg'; }

  function pctHtml(p) {
    return p == null ? '' : '<span class="vs-pct ' + (p >= 0 ? 'up' : 'down') + '">' + (p > 0 ? '+' : '') + p + '%</span>';
  }

  /** Planned working volume of a template or draft, shown as 计划容量. */
  function planVolume(tpl) { return STATS ? STATS.templateVolume(tpl) : 0; }

  /** Total and per-exercise volume against last time, for the workout in progress. */
  // Live Android patches retain the same history. Full reloads and the Harmony host replace it.
  let reference;
  function liveCompare(w) {
    const history = ui.model.history;
    if (!reference || reference.history !== history || reference.session !== w.session ||
        reference.name !== w.name || reference.start !== w.startedAt) {
      reference = { history, session: w.session, name: w.name, start: w.startedAt, base: STATS.comparisonBase(w, history) };
    }
    return STATS.compareVolumes(w, history, reference.base);
  }

  /**
   * During a workout the volume is still growing, so a negative change says little: below last time show how
   * far along it is ("达上次 62%"), above it the gain ("+8%").
   */
  function liveVs(v) {
    if (!v || !(v.previous > 0) || !(v.now > 0)) return '';
    return v.now >= v.previous ? pctHtml(v.pct)
      : '<span class="vs-pct down">达上次 ' + Math.round(v.now / v.previous * 100) + '%</span>';
  }

  /** Volume of every set in the workout as planned right now, done or not, warm-ups included: the 「/ 总量」 in the header. */
  function plannedVolume(w) {
    let v = 0;
    for (const g of w.moves || []) for (const row of g.sets || []) v += groupSetVolume(w, g, row, true);
    return Math.round(v);
  }

  function groupSetVolume(w, g, row, planned) {
    if (!row || (!planned && row[3] !== 1)) return 0;
    const mark = (w.marks || {})[row[0]] || {};
    const meta = moveMeta(g);
    if (STATS && STATS.setVolume) {
      return STATS.setVolume({ weight: row[1] / 10, reps: row[2], log: meta.log, sides: meta.sides, load: meta.load, side: mark.side || '' });
    }
    return (row[1] / 10) * row[2];
  }

  function groupTotals(w, g) {
    const meta = moveMeta(g);
    const marks = w.marks || {};
    let vol = 0, reps = 0, dur = 0, dist = 0, minAssist = 0;
    for (const s of g.sets || []) {
      if (s[3] !== 1) continue;
      const m = marks[s[0]] || {};
      const obj = { weight: s[1] / 10, reps: s[2], distance: m.d || 0, log: meta.log, sides: meta.sides, load: meta.load, side: m.side || '' };
      // Warm-ups add to volume, like everywhere else; reps, time and distance stay working-set totals.
      if (m.t === 'warmup') { vol += STATS ? STATS.setVolume(obj) : (s[1] / 10) * s[2]; continue; }
      if (STATS) {
        vol += STATS.setVolume(obj);
        reps += STATS.setReps(obj);
        dur += STATS.setDuration(obj);
        dist += STATS.setDistance(obj);
      } else {
        vol += (s[1] / 10) * s[2];
        reps += s[2];
      }
      if (meta.log === 'assisted_reps' && s[1] > 0) {
        const wkg = s[1] / 10;
        if (!minAssist || wkg < minAssist) minAssist = wkg;
      }
    }
    return { vol: Math.round(vol), reps, dur, dist, minAssist };
  }

  /** Under an exercise in the workout: this time so far against the last time it was trained. */
  function exVsLine(w, g, v) {
    const meta = moveMeta(g);
    if (meta.log === 'weight_reps') {
      if (!v || !(v.previous > 0)) return '';
      if (!(v.now > 0)) return '<div class="ex-vs tabular">上次容量 ' + volText(v.previous) + '</div>';
      return '<div class="ex-vs tabular">' + liveVs(v) + ' · 容量 ' + volText(v.now) + ' / 上次 ' + volText(v.previous) + '</div>';
    }
    const prev = reference.base.metrics.get(STATS.canonicalKey(g.key) + '/' + meta.log);
    if (!(prev > 0)) return '';
    const cur = groupTotals(w, g);
    if (meta.log === 'bw_reps' || meta.log === 'reps') {
      if (!cur.reps) return '<div class="ex-vs tabular">上次共 ' + prev + ' 次</div>';
      return '<div class="ex-vs tabular">本次 ' + cur.reps + ' 次 / 上次 ' + prev + ' 次</div>';
    }
    if (meta.log === 'assisted_reps') {
      if (!cur.minAssist) return '<div class="ex-vs tabular">上次最少辅助 −' + kg(Math.round(prev * 10)) + ' kg</div>';
      const better = cur.minAssist < prev;
      return '<div class="ex-vs tabular">' + (better ? '<span class="vs-pct up">辅助减少</span> · ' : '') +
        '本次 −' + kg(Math.round(cur.minAssist * 10)) + ' kg / 上次 −' + kg(Math.round(prev * 10)) + ' kg</div>';
    }
    if (meta.log === 'time' || meta.log === 'weight_time') {
      if (!cur.dur) return '<div class="ex-vs tabular">上次累计 ' + formatSec(prev) + '</div>';
      return '<div class="ex-vs tabular">本次 ' + formatSec(cur.dur) + ' / 上次 ' + formatSec(prev) + '</div>';
    }
    if (meta.log === 'distance_time' || meta.log === 'weight_distance') {
      if (!cur.dist) return '<div class="ex-vs tabular">上次 ' + formatDist(prev) + '</div>';
      return '<div class="ex-vs tabular">本次 ' + formatDist(cur.dist) + ' / 上次 ' + formatDist(prev) + '</div>';
    }
    return '';
  }

  function calcVolume(w) {
    if (!w) return 0;
    if (STATS && STATS.summary) return STATS.summary(w).volume;
    let total = 0;
    const groups = completedGroups(w);
    for (let i = 0; i < groups.length; i++) {
      for (let j = 0; j < groups[i].sets.length; j++) {
        const s = groups[i].sets[j];
        total += (s[1] / 10) * s[2];
      }
    }
    return Math.round(total);
  }

  function calcCounts(w) {
    let done = 0, total = 0;
    if (!w) return { done: 0, total: 0 };
    const kept = w.kept || [];
    for (let i = 0; i < kept.length; i++) {
      done += kept[i].sets.length;
      total += kept[i].sets.length;
    }
    const moves = w.moves || [];
    for (let i = 0; i < moves.length; i++) {
      for (let j = 0; j < moves[i].sets.length; j++) {
        total++;
        if (moves[i].sets[j][3] === 1) done++;
      }
    }
    return { done, total };
  }

  function findRowById(w, rowId) {
    if (!w) return null;
    for (let gi = 0; gi < (w.moves || []).length; gi++) {
      const g = w.moves[gi];
      for (let si = 0; si < g.sets.length; si++) {
        if (g.sets[si][0] === rowId) return { group: g, gi, row: g.sets[si], si };
      }
    }
    return null;
  }

  function currentFocus(w) {
    if (!w) return null;
    const exact = findRowById(w, w.selected);
    if (exact && !exact.row[3]) return exact;
    for (let gi = 0; gi < (w.moves || []).length; gi++) {
      const g = w.moves[gi];
      for (let si = 0; si < g.sets.length; si++) {
        if (!g.sets[si][3]) return { group: g, gi, row: g.sets[si], si };
      }
    }
    return null;
  }

  function hasTemplateChanged(w) {
    if (!w || !w.templateId) return false;
    const tpl = ui.model.templates.find(t => t.id === w.templateId);
    if (!tpl) return false;
    if (tpl.restSeconds !== w.restSeconds) return true;
    const a = tpl.moves || [], b = w.moves || [];
    if (a.length !== b.length) return true;
    const marks = w.marks || {};
    for (let i = 0; i < a.length; i++) {
      if (a[i].key !== b[i].key || a[i].sets.length !== b[i].sets.length) return true;
      const ma = moveMeta(a[i]), mb = moveMeta(b[i]);
      if (ma.log !== mb.log || ma.sides !== mb.sides || ma.load !== mb.load) return true;
      for (let j = 0; j < a[i].sets.length; j++) {
        if (a[i].sets[j][1] !== b[i].sets[j][1] || a[i].sets[j][2] !== b[i].sets[j][2]) return true;
        const da = a[i].sets[j][5] || 0;
        const db = (marks[b[i].sets[j][0]] && marks[b[i].sets[j][0]].d) || 0;
        if (da !== db || (a[i].sets[j][6] || '') !== (marks[b[i].sets[j][0]]?.side || '')) return true;
      }
    }
    return false;
  }

  // ==================== MAIN RENDERERS ====================
  let lastPage = '';
  function render() {
    const active = isActive();
    const page = ui.mode + ':' + ui.tab + ':' + (ui.tab === 'analysis' ? ui.analysisMode : ui.profilePage || '') + ':' + (INS && INS.active() ? 'ins' : '');
    const pane = bodyEl.querySelector('.scroll-pane');
    const keep = page === lastPage && pane ? pane.scrollTop : 0;
    lastPage = page;
    if (!active && ui.mode === 'active') ui.mode = 'tabs';

    if (ui.mode === 'active' && active) {
      tabBarEl.classList.add('hidden');
      miniBarEl.classList.add('hidden');
      renderActiveWorkout();
    } else if (ui.mode === 'editor' && ui.draft) {
      tabBarEl.classList.add('hidden');
      miniBarEl.classList.add('hidden');
      renderTemplateEditor();
    } else {
      ui.mode = 'tabs';
      tabBarEl.classList.remove('hidden');
      tabBarEl.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.tab === (ui.tab === 'analysis' ? 'history' : ui.tab));
      });
      if (INS && INS.active()) INS.renderInto(bodyEl);
      else if (ui.tab === 'train') renderTrainTab();
      else if (ui.tab === 'library') renderLibraryTab();
      else if (ui.tab === 'analysis') bodyEl.innerHTML = T.analysisPage();
      else if (ui.tab === 'profile') renderProfileTab();
      else renderHistoryTab();
      const next = keep && bodyEl.querySelector('.scroll-pane');
      if (next && !next.scrollTop) next.scrollTop = keep;

      if (active) {
        const w = ui.model.workout;
        const c = calcCounts(w);
        miniBarEl.classList.remove('hidden');
        miniBarEl.innerHTML =
          '<div class="mini-card" data-act="resumeActive">' +
            '<div style="display:flex;align-items:center;gap:10px;min-width:0;">' +
              '<span style="width:9px;height:9px;border-radius:50%;background:var(--accent);box-shadow:0 0 8px var(--accent-glow);flex-shrink:0;"></span>' +
              '<div style="min-width:0;">' +
                '<div style="font-size:13px;font-weight:800;color:var(--ink-strong);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + esc(w.name) + ' · 进行中</div>' +
                '<div id="mini-elapsed" class="tabular" style="font-size:12px;color:var(--muted);">' + formatDur(T.elapsed(w)) + ' · ' + c.done + '/' + c.total + ' 组</div>' +
              '</div>' +
            '</div>' +
            '<span class="btn btn-primary btn-pill btn-sm">回到训练</span>' +
          '</div>';
      } else {
        miniBarEl.classList.add('hidden');
        miniBarEl.innerHTML = '';
      }
    }

    renderRestBar();
    renderOverlay();
  }

  // Only the foreground workout sees these lines. No toasts or system notifications.
  function coachLine(w, done, now) {
    if (w.pausedAt) return '歇会儿，等你。';
    if (!done) return '今天想练哪儿？';
    if (w.restUntil > 0 && now >= w.restUntil) return '起来，再顶一组。';
    if (w.restUntil > now && now - w.restStarted >= 2300) return '喘口气，一会儿继续。';
    return '挺能干啊。';
  }

  function renderRestBar() {
    const w = ui.model.workout;
    const show = isActive() && ui.mode === 'active';
    const remain = show ? Math.max(0, Math.ceil((w.restUntil - Date.now()) / 1000)) : 0;
    if (!show || remain <= 0) {
      restBarEl.classList.add('hidden');
      restBarEl.innerHTML = '';
      return;
    }
    const total = Math.max(1, Math.round((w.restUntil - (w.restStarted || (w.restUntil - w.restSeconds * 1000))) / 1000));
    const pct = Math.min(100, Math.max(0, (remain / total) * 100));
    const cur = currentFocus(w);
    restBarEl.classList.remove('hidden');
    // Keep the controls mounted while the timer ticks, including during a long press.
    if (restBarEl.firstElementChild) {
      restBarEl.querySelector('.rest-fill').style.width = pct + '%';
      restBarEl.querySelector('.rest-time').textContent = formatDur(remain * 1000);
      restBarEl.querySelector('.rest-next').textContent = cur ? '下一组 · ' + cur.group.name + ' 第 ' + (cur.si + 1) + ' 组' : '全部组已完成';
      return;
    }
    restBarEl.innerHTML =
      '<div class="rest-card">' +
        '<div class="rest-track"><div class="rest-fill" style="width:' + pct + '%;"></div></div>' +
        '<div class="rest-inner">' +
          '<div style="min-width:0;">' +
            '<div style="display:flex;align-items:baseline;gap:8px;">' +
              '<span class="rest-label">组间休息</span>' +
              '<span class="rest-time tabular">' + formatDur(remain * 1000) + '</span>' +
            '</div>' +
            '<div class="rest-next">' + (cur ? ('下一组 · ' + esc(cur.group.name) + ' 第 ' + (cur.si + 1) + ' 组') : '全部组已完成') + '</div>' +
          '</div>' +
          '<div class="rest-btns">' +
            '<button type="button" class="btn btn-sm tabular" data-act="restDelta" data-val="-10">−10</button>' +
            '<button type="button" class="btn btn-sm tabular" data-act="restDelta" data-val="10">+10</button>' +
            '<button type="button" class="btn btn-amber btn-sm" data-act="restDelta" data-val="0">跳过</button>' +
          '</div>' +
        '</div>' +
      '</div>';
  }

  const PLUS_SVG = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>';
  const CHEVRON_SVG = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>';

  function planSets(tpl) { return (tpl.moves || []).reduce((n, m) => n + m.sets.length, 0); }
  function planChips(tpl, max) {
    const moves = tpl.moves || [];
    return moves.slice(0, max).map(m => '<span class="plan-chip">' + esc(m.name) + '</span>').join('') +
      (moves.length > max ? '<span class="plan-chip more tabular">+' + (moves.length - max) + '</span>' : '');
  }

  // 训练 home: 下一练 on top, then tiles for the schedule and plan library, then the user's plans.
  function renderTrainTab() {
    const templates = T.filterPlans(ui.model.templates || []);
    const all = ui.model.templates || [];
    const active = isActive();
    const info = T.scheduleInfo ? T.scheduleInfo() : { on: false, next: null, waiting: null, method: '' };
    const next = active ? null : info.next;
    const folder = T.planFolder ? T.planFolder() : '';

    const hero = active ? '' : next
      ? '<section class="bento-hero">' +
          '<div class="bento-kicker tabular"><span>今天 · 下一练</span><span>' + (next.moves || []).length + ' 个动作 · ' + planSets(next) + ' 组</span></div>' +
          '<div class="bento-hero-title">' + esc(next.name) + '</div>' +
          '<div class="plan-chips">' + planChips(next, 3) + '</div>' +
          '<div class="bento-hero-actions">' +
            '<button type="button" class="btn btn-primary bento-go" data-tool="planned" data-ref="' + next.id + '">开始训练</button>' +
            '<button type="button" class="btn bento-ghost" data-act="previewTpl" data-id="' + next.id + '">预览</button>' +
          '</div>' +
        '</section>'
      : '<section class="bento-hero">' +
          '<div class="bento-kicker"><span>今天</span></div>' +
          '<div class="bento-hero-title">今天想练哪儿？</div>' +
          '<div class="bento-hero-sub">' + (all.length ? '从下面的计划开始，或边练边加动作。' : '先开一场空白训练，或新建一套计划。') + '</div>' +
          '<div class="bento-hero-actions">' +
            '<button type="button" class="btn btn-primary bento-go" data-act="startBlank">开始空白训练</button>' +
          '</div>' +
        '</section>';

    const scheduleSub = info.waiting ? esc(info.waiting.date) + ' · ' + esc(info.waiting.plan.name)
      : info.on ? (info.next ? esc(info.detail) : '今天没有待练计划 · ' + esc(info.detail)) : '固定星期或完成后轮换';
    const tiles =
      '<button type="button" class="bento-tile" data-tool="schedule">' +
        '<span class="bento-label"><i class="bento-dot"></i>排程与轮换</span>' +
        '<b>' + (info.on ? esc(info.method) : '未设置') + '</b>' +
        '<span class="bento-sub">' + scheduleSub + '</span>' +
      '</button>' +
      '<button type="button" class="bento-tile" data-tool="presets">' +
        '<span class="bento-label"><i class="bento-dot"></i>课表库</span>' +
        '<b>现成计划</b>' +
        '<span class="bento-sub">按场地挑一套导入</span>' +
      '</button>';

    const cardsHtml = templates.map(tpl =>
      '<section class="card tpl-card drag-item" data-drag-handle data-act="previewTpl" data-id="' + tpl.id + '">' +
        '<div class="tpl-top">' +
          '<div style="min-width:0;flex:1;">' +
            '<div class="tpl-title">' + esc(tpl.name) + '</div>' +
            '<div class="tpl-meta tabular">' + tpl.moves.length + ' 个动作 · ' + planSets(tpl) + ' 组 · 休息 ' + (tpl.restSeconds ? tpl.restSeconds + 's' : '关闭') +
              (planVolume(tpl) ? ' · <b class="tpl-vol">' + volText(planVolume(tpl)) + '</b>' : '') + '</div>' +
          '</div>' +
        '</div>' +
        '<div class="plan-chips">' + planChips(tpl, 4) + '</div>' +
        '<div class="tpl-actions">' +
          T.html('planCard', tpl) +
          '<button type="button" class="btn btn-sm" data-act="editTpl" data-id="' + tpl.id + '">编辑</button>' +
          (active ? '' : '<button type="button" class="btn btn-primary btn-pill btn-sm" data-act="startTpl" data-id="' + tpl.id + '">开始</button>') +
        '</div>' +
      '</section>'
    ).join('');

    bodyEl.innerHTML =
      '<div class="scroll-pane"><div class="page-pad">' +
        '<div class="page-head">' +
          '<div><div class="brand-line">' + INS.iconSvg(20) + '来硬的</div><h1 class="page-title">训练</h1></div>' +
          '<button type="button" class="icon-btn icon-btn-lg" data-act="openCreate" aria-label="新建或导入计划">' + PLUS_SVG + '</button>' +
        '</div>' +
        (ui.model.personal?.banter && !active ? '<div class="coach-line">今天想练哪儿？</div>' : '') +
        '<div class="bento">' +
          hero +
          tiles +
          (INS ? INS.homeReports() : '') +
          (active || !next ? '' : '<button type="button" class="bento-blank" data-act="startBlank">' + PLUS_SVG + '<span>开始空白训练</span><small>边练边加动作</small></button>') +
        '</div>' +
        '<div class="section-bar"><span>我的训练计划</span><span class="section-tools">' +
          (templates.length > 1 ? '<span class="drag-hint">长按拖动排序</span>' : '') +
          '<button type="button" class="section-link" data-tool="folders">' + (folder ? esc(folder) : '文件夹') + CHEVRON_SVG + '</button></span></div>' +
        (cardsHtml ? '<div class="drag-list" data-list="tpl">' + cardsHtml + '</div>'
          : '<div class="card empty-card">' + (folder ? '这个文件夹里还没有计划' : '还没有训练计划，点右上角「＋」新建或导入') + '</div>') +
      '</div></div>';
  }

  // ＋ on the home page: every way to add a plan, in one sheet.
  function openCreateMenu() {
    const item = (attrs, title, sub) => '<button type="button" class="create-item" data-close="1" ' + attrs + '><b>' + title + '</b><span>' + sub + '</span>' + CHEVRON_SVG + '</button>';
    T.show('新建计划',
      '<div class="create-menu">' +
        item('data-act="newTpl"', '新建模板', '从动作库挑选动作，存成一套') +
        item('data-act="bridge" data-cmd="readClipboard"', '粘贴导入', '粘贴计划码或整段计划文字') +
        item('data-tool="presets"', '从课表库添加', '按当前场地挑一套现成计划') +
      '</div>');
  }

  function hasTimeWeight(g, meta) {
    return meta.log === 'time' && (!!ui.timeWeightOn[g.key] || (g.sets || []).some(s => s[1] > 0));
  }

  function weightColLabel(meta) {
    if (meta.log === 'bw_reps' || (meta.log === 'time' && meta.load === 'added')) return '附加 (+kg)';
    if (meta.log === 'assisted_reps') return '辅助 (−kg)';
    if (meta.load === 'per_hand') return '每只 (kg)';
    if (meta.load === 'one') return '单只 (kg)';
    if (meta.log === 'weight_time' || meta.log === 'weight_distance') return '负重 (kg)';
    return '重量 (kg)';
  }

  function secondColLabel(meta, isSplit) {
    const perSide = !isSplit && (meta.sides === 'single' || meta.sides === 'alternating');
    if (meta.log === 'time' || meta.log === 'weight_time' || meta.log === 'distance_time') {
      return perSide ? '每侧时长' : '时长';
    }
    if (meta.log === 'weight_distance') return perSide ? '每侧距离' : '距离';
    return perSide ? '每侧次数' : '次数';
  }

  function metaBadgesHtml(meta, isSplit) {
    const badges = [];
    if (meta.load === 'per_hand') badges.push('<span class="ex-meta-badge accent">每只计重 (×2)</span>');
    else if (meta.load === 'one') badges.push('<span class="ex-meta-badge">单只计重</span>');
    if (meta.sides === 'single') {
      badges.push(isSplit ? '<span class="ex-meta-badge accent">左右分记 (L/R)</span>' : '<span class="ex-meta-badge accent">每侧记次 (×2)</span>');
    } else if (meta.sides === 'alternating') {
      badges.push('<span class="ex-meta-badge">交替每侧 (×2)</span>');
    }
    return badges.length ? '<div class="ex-meta-row">' + badges.join('') + '</div>' : '';
  }

  function setGridClass(meta, isDraft, showTimeWeight) {
    const log = meta.log;
    if (isDraft) {
      if (log === 'reps' || (log === 'time' && !showTimeWeight)) return 'set-cols-1-draft';
      return 'set-cols-2-draft';
    }
    if (log === 'reps') return 'set-cols-1';
    if (log === 'weight_time' || (log === 'time' && showTimeWeight)) return 'set-cols-wt';
    return '';
  }

  function setHeadHtml(meta, isDraft, showTimeWeight, isSplit) {
    const log = meta.log;
    const cls = setGridClass(meta, isDraft, showTimeWeight);
    const tail = isDraft ? '' : '完成';
    const col2 = secondColLabel(meta, isSplit);
    let cols;
    if (log === 'reps') {
      cols = '<span>组</span><span>' + col2 + '</span><span>' + tail + '</span>';
    } else if (log === 'time') {
      if (isDraft) {
        cols = showTimeWeight
          ? '<span>组</span><span>附加 (+kg)</span><span>目标' + col2 + '</span><span></span>'
          : '<span>组</span><span>目标' + col2 + '</span><span></span>';
      } else {
        cols = showTimeWeight
          ? '<span>组</span><span>附加 (+kg)</span><span>' + col2 + '</span><span></span><span>完成</span>'
          : '<span>组</span><span>' + col2 + '</span><span>计时</span><span>完成</span>';
      }
    } else if (log === 'weight_time') {
      cols = isDraft
        ? '<span>组</span><span>' + weightColLabel(meta) + '</span><span>目标' + col2 + '</span><span></span>'
        : '<span>组</span><span>' + weightColLabel(meta) + '</span><span>' + col2 + '</span><span></span><span>完成</span>';
    } else if (log === 'distance_time') {
      cols = '<span>组</span><span>距离</span><span>' + col2 + '</span><span>' + tail + '</span>';
    } else if (log === 'weight_distance') {
      cols = '<span>组</span><span>' + weightColLabel(meta) + '</span><span>' + col2 + '</span><span>' + tail + '</span>';
    } else {
      cols = '<span>组</span><span>' + weightColLabel(meta) + '</span><span>' + col2 + '</span><span>' + tail + '</span>';
    }
    return '<div class="set-head' + (cls ? ' ' + cls : '') + '">' + cols + '</div>';
  }

  function weightBtnText(meta, tenths) {
    if (meta.log === 'bw_reps' || meta.log === 'time') return tenths > 0 ? '+' + kg(tenths) : '自重';
    if (meta.log === 'assisted_reps') return tenths > 0 ? '−' + kg(tenths) : '0';
    return kg(tenths);
  }

  function weightBtnClass(meta, tenths) {
    if ((meta.log === 'bw_reps' || meta.log === 'time') && !tenths) return ' val-muted';
    if (meta.log === 'assisted_reps' && tenths > 0) return ' val-assist';
    return '';
  }

  function inlineTimerHtml(t) {
    const cur = timerCurrentSec(t);
    const alertCls = t.mode === 'down' && cur === 0 && !t.running && t.elapsedMs > 0 ? ' done-alert' : '';
    return (
      '<div class="inline-timer' + alertCls + '" data-timer-row="' + t.rowId + '">' +
        '<div class="inline-timer-top">' +
          '<div class="inline-timer-modes">' +
            '<button type="button" class="inline-timer-mode' + (t.mode === 'up' ? ' on' : '') + '" data-act="timerMode" data-mode="up">正计时</button>' +
            '<button type="button" class="inline-timer-mode' + (t.mode === 'down' ? ' on' : '') + '" data-act="timerMode" data-mode="down">倒计时 ' + formatSec(t.targetSec) + '</button>' +
          '</div>' +
          '<div id="inline-timer-clock" class="inline-timer-clock tabular">' + formatSec(cur) + '</div>' +
        '</div>' +
        '<div class="inline-timer-ops">' +
          '<button type="button" class="btn ' + (t.running ? '' : 'btn-accent-soft') + '" data-act="timerToggle">' + (t.running ? '⏸ 暂停' : '▶ 开始') + '</button>' +
          '<button type="button" class="btn" data-act="timerReset">重置</button>' +
          '<button type="button" class="btn btn-primary" data-act="timerDone">完成并填入</button>' +
        '</div>' +
      '</div>'
    );
  }

  function collapsedStatText(w, g, gd, vsItem) {
    const meta = moveMeta(g);
    const t = groupTotals(w, g);
    let extra = '';
    if (meta.log === 'weight_reps') {
      extra = (t.vol ? ' · ' + volText(t.vol) : '') + (liveVs(vsItem) ? ' · ' + liveVs(vsItem) : '');
    } else if (meta.log === 'bw_reps') {
      extra = (t.reps ? ' · ' + t.reps + ' 次' : '') + (t.vol ? ' · +' + volText(t.vol) : '');
    } else if (meta.log === 'assisted_reps') {
      extra = (t.minAssist ? ' · 最少 −' + kg(Math.round(t.minAssist * 10)) + ' kg' : '') + (t.reps ? ' · ' + t.reps + ' 次' : '');
    } else if (meta.log === 'reps') {
      extra = t.reps ? ' · ' + t.reps + ' 次' : '';
    } else if (meta.log === 'time' || meta.log === 'weight_time') {
      extra = t.dur ? ' · ' + formatSec(t.dur) : '';
    } else if (meta.log === 'distance_time' || meta.log === 'weight_distance') {
      extra = (t.dist ? ' · ' + formatDist(t.dist) : '') + (t.dur ? ' · ' + formatSec(t.dur) : '');
    }
    return gd + '/' + g.sets.length + ' 组' + extra;
  }

  function renderActiveWorkout() {
    const prevScroll = bodyEl.querySelector('.scroll-pane');
    const savedTop = prevScroll ? prevScroll.scrollTop : 0;
    const w = ui.model.workout;
    const c = calcCounts(w);
    const metric = trainingMetric([w]);
    const vs = liveCompare(w);
    const focus = currentFocus(w);
    const online = !!ui.model.online;
    const marks = w.marks || {};

    const tools = T.html('training',w);
    const movesHtml = !(w.moves || []).length
      ? '<div class="card" style="text-align:center;padding:24px;"><div style="font-weight:800;color:var(--ink-strong);">空白训练已就绪</div><div style="font-size:12px;color:var(--muted);margin-top:4px;">点击下方「添加动作」从动作库挑选动作</div></div>'
      : w.moves.map((g, gi) => {
          const ex = resolveEx(g.key);
          const meta = moveMeta(g);
          const gd = g.sets.filter(s => s[3] === 1).length;
          const allDone = g.sets.length > 0 && gd === g.sets.length;
          const isCollapsed = isFolded(w, g, gi);
          const showTW = hasTimeWeight(g, meta);
          const gridCls = setGridClass(meta, false, showTW);
          const recBadge = ex && ex.rc ? '<span class="ex-log-tag recovery">恢复</span>' : '';

          if (isCollapsed) {
            return (
              '<section class="ex-card ex-card-collapsed ' + (allDone ? 'all-done' : '') + '" data-act="toggleFold" data-gi="' + gi + '">' +
                '<div class="ex-id-group">' +
                  gifHtml(g.key, 'gif-sm') +
                  '<div style="min-width:0;">' +
                    '<div class="ex-name">' + (gi + 1) + '. ' + esc(g.name) + recBadge + '</div>' +
                    '<div class="ex-sub tabular" style="color:' + (allDone ? 'var(--success)' : 'var(--muted)') + ';">' + collapsedStatText(w, g, gd, vs.byKey[g.key]) + '</div>' +
                  '</div>' +
                '</div>' +
                '<div style="display:flex;align-items:center;gap:8px;flex-shrink:0;">' +
                  (allDone ? '<span style="width:22px;height:22px;border-radius:50%;background:var(--success);color:var(--success-ink);display:inline-flex;align-items:center;justify-content:center;font-size:12px;font-weight:900;">✓</span>' : '') +
                  '<span style="font-size:12px;color:var(--muted);font-weight:700;">展开 ▾</span>' +
                '</div>' +
              '</section>'
            );
          }

          const labels = setLabels(g.sets, s => (marks[s[0]] || {}).t, s => (marks[s[0]] || {}).side);
          const splitGroup = isSplitGroup(w, g);
          const rows = g.sets.map((s, si) => {
            const done = s[3] === 1;
            const isFoc = !!(focus && focus.row[0] === s[0]);
            const mark = marks[s[0]] || {};
            const dist = mark.d || 0;
            const side = mark.side || '';
            const sideCls = side === 'L' ? ' side-l' : side === 'R' ? ' side-r' : '';
            const prevRow = si > 0 ? g.sets[si - 1] : null;
            const prevSide = prevRow ? ((marks[prevRow[0]] || {}).side || '') : '';
            const switchSideHint = !done && side === 'R' && prevRow && prevRow[3] === 1 && prevSide === 'L';
            const cls = 'set-row' + (gridCls ? ' ' + gridCls : '') + (done ? ' done' : isFoc ? ' focused' : '') + (labels[si] === '热' ? ' warmup' : '');
            const tActive = ui.timer && ui.timer.rowId === s[0] ? ui.timer : null;

            let cells = '';
            if (meta.log === 'reps') {
              cells = '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="reps">' + s[2] + '</button>';
            } else if (meta.log === 'time') {
              const tBtnLabel = tActive ? (tActive.running ? '⏸ ' : '▶ ') + formatSec(timerCurrentSec(tActive)) : '▶ 计时';
              if (showTW) {
                cells =
                  '<button type="button" class="val-btn tabular' + weightBtnClass(meta, s[1]) + '" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="weight">' + weightBtnText(meta, s[1]) + '</button>' +
                  '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="time">' + formatSec(s[2]) + '</button>' +
                  '<button type="button" id="timer-btn-' + s[0] + '" class="val-btn val-timer val-timer-mini' + (tActive && tActive.running ? ' running' : '') + '" data-act="timerOpen" data-id="' + s[0] + '" aria-label="计时">' + (tActive && tActive.running ? '⏸' : '▶') + '</button>';
              } else {
                cells =
                  '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="time">' + formatSec(s[2]) + '</button>' +
                  '<button type="button" id="timer-btn-' + s[0] + '" class="val-btn val-timer tabular' + (tActive && tActive.running ? ' running' : '') + '" data-act="timerOpen" data-id="' + s[0] + '">' + tBtnLabel + '</button>';
              }
            } else if (meta.log === 'weight_time') {
              cells =
                '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="weight">' + kg(s[1]) + '</button>' +
                '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="time">' + formatSec(s[2]) + '</button>' +
                '<button type="button" id="timer-btn-' + s[0] + '" class="val-btn val-timer val-timer-mini' + (tActive && tActive.running ? ' running' : '') + '" data-act="timerOpen" data-id="' + s[0] + '" aria-label="计时">' + (tActive && tActive.running ? '⏸' : '▶') + '</button>';
            } else if (meta.log === 'distance_time') {
              cells =
                '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="distance">' + formatDist(dist) + '</button>' +
                '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="time">' + formatSec(s[2]) + '</button>';
            } else if (meta.log === 'weight_distance') {
              cells =
                '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="weight">' + kg(s[1]) + '</button>' +
                '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="distance">' + formatDist(dist) + '</button>';
            } else {
              cells =
                '<button type="button" class="val-btn tabular' + weightBtnClass(meta, s[1]) + '" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="weight">' + weightBtnText(meta, s[1]) + '</button>' +
                '<button type="button" class="val-btn tabular" data-act="openPad" data-target="active" data-id="' + s[0] + '" data-field="reps">' + s[2] + '</button>';
            }

            const pace = meta.log === 'distance_time' && dist >= 400 && s[2] > 0 ? formatPace(s[2] / (dist / 1000)) : '';
            return (
              '<div class="set-item' + (done ? ' done' : isFoc ? ' focused' : '') + '">' +
              '<div class="' + cls + '">' +
                '<button type="button" class="set-idx tabular' + sideCls + '" data-act="focusSet" data-id="' + s[0] + '">' +
                  '<span>' + labels[si] + '</span>' +
                  (isFoc ? '<span style="width:5px;height:5px;border-radius:50%;background:var(--accent);"></span>' : '') +
                '</button>' +
                cells +
                '<div class="set-ops">' +
                  (g.sets.length > 1 ? '<button type="button" class="del-set-btn" data-act="removeSet" data-gi="' + gi + '" data-si="' + si + '">×</button>' : '') +
                  '<button type="button" class="done-btn ' + (done ? 'checked' : '') + '" data-act="toggleDone" data-id="' + s[0] + '" data-prev="' + s[3] + '">✓</button>' +
                '</div>' +
                (pace ? '<div class="set-sub-note tabular">配速 ' + pace + '</div>' : '') +
                (switchSideHint ? '<div class="set-sub-note side-next-hint">已完成左侧，请直接换右侧</div>' : '') +
              '</div>' +
              '<div class="tool-set">'+T.html('set',g,gi,s)+'</div>' +
              (tActive ? inlineTimerHtml(tActive) : '') +
              '</div>'
            );
          }).join('');

          return (
            '<section class="ex-card">' +
              // The tools sit on the name's row, so the lines under it (parts, volume against last time) get the full width.
              '<div class="ex-head">' +
                '<div class="ex-id-group" data-act="exDetail" data-key="' + esc(g.key) + '">' +
                  gifHtml(g.key, 'gif-sm') +
                  '<div class="ex-text">' +
                    '<div class="ex-title-row">' +
                      '<div class="ex-name">' + (gi + 1) + '. ' + esc(g.name) + recBadge + '</div>' +
                      '<div class="ex-tools">' +
                        '<button type="button" class="tool-chip" data-act="openPicker" data-mode="replace" data-gi="' + gi + '">换</button>' +
                        '<button type="button" class="tool-chip" data-act="toggleFold" data-gi="' + gi + '">收起</button>' +
                        '<button type="button" class="tool-chip" data-act="openMoveMenu" data-target="active" data-gi="' + gi + '" aria-label="记录设置">⋯</button>' +
                        '<button type="button" class="tool-chip danger" data-act="removeMove" data-gi="' + gi + '">✕</button>' +
                      '</div>' +
                    '</div>' +
                    '<div class="ex-sub tabular">' + (ex ? esc(ex.p + ' · ' + ex.e) + ' · ' : '') + gd + '/' + g.sets.length + ' 组</div>' +
                    muscleLabels(ex) +
                    metaBadgesHtml(meta, splitGroup) +
                    exVsLine(w, g, vs.byKey[g.key]) +
                  '</div>' +
                '</div>' +
              '</div>' +
              T.html('group',w,g,gi) +
              setHeadHtml(meta, false, showTW, splitGroup) +
              '<div class="set-table">' + rows + '</div>' +
              '<div class="add-set-row">' +
                (supportsWarmup(meta.log) ? '<button type="button" class="add-set-btn" data-act="addWarmup" data-gi="' + gi + '">＋ 热身组</button>' : '') +
                '<button type="button" class="add-set-btn" data-act="addSet" data-gi="' + gi + '">＋ 添加一组</button>' +
              '</div>' +
            '</section>'
          );
        }).join('');

    bodyEl.innerHTML =
      '<header class="active-header">' +
        '<div class="active-bar">' +
          '<button type="button" class="icon-btn" data-act="minimizeActive" aria-label="收起">‹</button>' +
          '<div class="active-center">' +
            '<div class="active-name">' + esc(w.name) + '</div>' +
          '</div>' +
          // The watch link is a small status button: green dot when connected, tap to reconnect.
          '<button type="button" class="watch-pill ' + (online ? 'online' : 'offline') + '" data-act="bridge" data-cmd="reconnect" aria-label="手表连接 · 点按重连" title="手表连接 · 点按重连">' +
            '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 2h6l.8 3.2A6 6 0 0 1 18 10v4a6 6 0 0 1-2.2 4.8L15 22H9l-.8-3.2A6 6 0 0 1 6 14v-4a6 6 0 0 1 2.2-4.8z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/><path d="M12 9v3l2 1.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/></svg>' +
            '<span class="dot"></span>' +
          '</button>' +
          '<button type="button" class="btn btn-pill btn-sm btn-end" data-act="openFinish">结束</button>' +
        '</div>' +
        (ui.model.personal?.banter ? '<div id="coach" class="coach-line" role="status">' + coachLine(w, c.done, Date.now()) + '</div>' : '') +
        '<div class="metric-strip">' +
          '<div class="metric-box"><span class="metric-label">用时</span><span id="active-elapsed" class="metric-val tabular">' + formatDur(T.elapsed(w)) + '</span></div>' +
          volumeBox(w, metric, vs.total) +
          '<div class="metric-box"><span class="metric-label">进度</span><span class="metric-val tabular">' + c.done + '/' + c.total + '</span></div>' +
        '</div>' +
      '</header>' +
      '<div class="scroll-pane"><div class="workout-list">' +
        tools + (w.pausedAt ? '<div class="card">暂停期间不计入有效训练时长</div>' : movesHtml) +
        '<div class="workout-footer-grid">' +
          '<button type="button" class="btn btn-accent-soft" data-act="openPicker" data-mode="add">＋ 添加动作</button>' +
          '<button type="button" class="btn tabular" data-act="openRestSetting">休息 · ' + (w.restSeconds ? w.restSeconds + 's' : '关闭') + '</button>' +
        '</div>' +
      '</div></div>';

    const nextScroll = bodyEl.querySelector('.scroll-pane');
    if (nextScroll && savedTop) nextScroll.scrollTop = savedTop;
  }

  /** Header volume: done / planned (warm-ups in), with last time's total of this plan under it. */
  function volumeBox(w, metric, total) {
    const planned = plannedVolume(w);
    if (metric.label !== '容量' || !(planned > 0)) {
      return '<div class="metric-box"><span class="metric-label">' + metric.label + '</span><span class="metric-val lime tabular">' + metric.value.replace(' ', '') + '</span></div>';
    }
    const num = v => v >= 10000 ? (v / 1000).toFixed(1) + 't' : Math.round(v).toLocaleString('en-US');
    const unit = Math.max(total.now, planned) >= 10000 ? '' : 'kg';
    const last = total.previous > 0
      ? ' · 上次 ' + num(total.previous) + (total.now >= total.previous ? ' ' + pctHtml(total.pct) : '')
      : '';
    return '<div class="metric-box metric-vol"><span class="metric-label tabular">容量' + last + '</span>' +
      '<span class="metric-val lime tabular">' + num(total.now) + '<small>/' + num(Math.max(planned, total.now)) + unit + '</small></span></div>';
  }

  function renderTemplateEditor() {
    const d = ui.draft;
    const previous = bodyEl.querySelector('.editor-pane');
    const savedTop = previous ? previous.scrollTop : 0;
    const movesHtml = d.moves.map((g, gi) => {
      const meta = moveMeta(g);
      const showTW = hasTimeWeight(g, meta);
      const gridCls = setGridClass(meta, true, showTW);
      const split = g.sets.some(s => s[6]);
      const ex = resolveEx(g.key);
      const labels = setLabels(g.sets, s => s[4], s => s[6]);
      const rows = g.sets.map((s, si) => {
        const dist = s[5] || 0;
        let cells = '';
        if (meta.log === 'reps') {
          cells = '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="reps">' + s[2] + '</button>';
        } else if (meta.log === 'time') {
          cells = (showTW ? '<button type="button" class="val-btn tabular' + weightBtnClass(meta, s[1]) + '" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="weight">' + weightBtnText(meta, s[1]) + '</button>' : '') +
            '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="time">' + formatSec(s[2]) + '</button>';
        } else if (meta.log === 'weight_time') {
          cells =
            '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="weight">' + kg(s[1]) + '</button>' +
            '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="time">' + formatSec(s[2]) + '</button>';
        } else if (meta.log === 'distance_time') {
          cells =
            '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="distance">' + formatDist(dist) + '</button>' +
            '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="time">' + formatSec(s[2]) + '</button>';
        } else if (meta.log === 'weight_distance') {
          cells =
            '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="weight">' + kg(s[1]) + '</button>' +
            '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="distance">' + formatDist(dist) + '</button>';
        } else {
          cells =
            '<button type="button" class="val-btn tabular' + weightBtnClass(meta, s[1]) + '" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="weight">' + weightBtnText(meta, s[1]) + '</button>' +
            '<button type="button" class="val-btn tabular" data-act="openPad" data-target="draft" data-gi="' + gi + '" data-si="' + si + '" data-field="reps">' + s[2] + '</button>';
        }
        return (
          '<div class="set-item">' +
          '<div class="set-row ' + gridCls + (labels[si] === '热' ? ' warmup' : '') + '">' +
            '<div class="set-idx tabular">' + labels[si] + '</div>' +
            cells +
            '<button type="button" class="del-set-btn" data-act="draftRemoveSet" data-gi="' + gi + '" data-si="' + si + '" ' + (g.sets.length <= 1 ? 'disabled style="opacity:0.35;"' : '') + '>×</button>' +
          '</div>' +
          '<div class="tool-set">' + T.html('target',g,gi,s,si) + '</div>' +
          '</div>'
        );
      }).join('');
      return (
        '<section class="ex-card drag-item">' +
          '<div class="ex-head" data-drag-handle>' +
            // Same head as in a workout: tools on the name's row, so 主/辅 muscles get the full width below.
            '<div class="ex-id-group" data-act="exDetail" data-key="' + esc(g.key) + '">' +
              gifHtml(g.key, 'gif-sm') +
              '<div class="ex-text">' +
                '<div class="ex-title-row">' +
                  '<div class="ex-name">' + (gi + 1) + '. ' + esc(g.name) + '</div>' +
                  '<div class="ex-tools">' +
                    '<button type="button" class="tool-chip" data-act="openPicker" data-mode="draftReplace" data-gi="' + gi + '">换</button>' +
                    '<button type="button" class="tool-chip" data-act="openMoveMenu" data-target="draft" data-gi="' + gi + '" aria-label="记录设置">⋯</button>' +
                    '<button type="button" class="tool-chip danger" data-act="draftRemoveMove" data-gi="' + gi + '">✕</button>' +
                  '</div>' +
                '</div>' +
                (ex ? '<div class="ex-sub tabular">' + esc(ex.p + ' · ' + ex.e) + ' · ' + g.sets.length + ' 组</div>' : '') +
                muscleLabels(ex) +
              '</div>' +
            '</div>' +
          '</div>' +
          metaBadgesHtml(meta, split) +
          T.html("draftGroup",g,gi) +
          setHeadHtml(meta, true, showTW, split) +
          '<div class="set-table">' + rows + '</div>' +
          '<div class="add-set-row">' +
            (supportsWarmup(meta.log) ? '<button type="button" class="add-set-btn" data-act="draftAddWarmup" data-gi="' + gi + '">＋ 热身组</button>' : '') +
            '<button type="button" class="add-set-btn" data-act="draftAddSet" data-gi="' + gi + '">＋ 添加一组</button>' +
          '</div>' +
        '</section>'
      );
    }).join('');

    bodyEl.innerHTML =
      '<header class="active-header">' +
        '<div class="active-bar">' +
          '<button type="button" class="icon-btn" data-act="closeEditor">‹</button>' +
          '<div class="active-center"><div class="active-name">' + (d.id ? '编辑模板' : '新建模板') + '</div></div>' +
          '<button type="button" class="btn btn-primary btn-pill btn-sm" data-act="saveDraft">保存</button>' +
        '</div>' +
      '</header>' +
      '<div class="scroll-pane editor-pane"><div class="workout-list">' +
        '<div class="card" style="display:flex;flex-direction:column;gap:10px;">' +
          '<div><div style="font-size:12px;color:var(--muted);margin-bottom:6px;">模板名称</div>' +
            '<input id="draft-name" class="text-input" maxlength="30" placeholder="例如：推日分化 · 胸肩三头" value="' + esc(d.name) + '"></div>' +
          '<div style="display:flex;align-items:center;justify-content:space-between;">' +
            '<span style="font-size:13px;font-weight:700;">默认组间休息</span>' +
            '<button type="button" class="btn btn-sm tabular" data-act="openDraftRest">' + (d.restSeconds ? d.restSeconds + ' 秒' : '关闭') + '</button>' +
          '</div>' +
          '<div style="display:flex;align-items:center;justify-content:space-between;">' +
            '<span style="font-size:13px;font-weight:700;">计划容量</span>' +
            '<span class="tabular tpl-vol" id="draft-volume">' + volText(planVolume(d)) + '</span>' +
          '</div>' +
          T.html('draftPlan', d) +
        '</div>' +
        (d.moves.length > 1 ? '<div class="drag-hint editor-hint">长按动作名称可拖动调整顺序</div>' : '') +
        (movesHtml ? '<div class="drag-list" data-list="draft">' + movesHtml + '</div>'
          : '<div class="card" style="text-align:center;color:var(--muted);">请点击下方添加至少一个动作</div>') +
        '<button type="button" class="btn btn-accent-soft btn-wide" data-act="openPicker" data-mode="draftAdd">＋ 添加动作</button>' +
        (d.id ? '<button type="button" class="btn btn-danger btn-wide" data-act="deleteDraft">删除该模板</button>' : '') +
      '</div></div>';

    const nameInput = document.getElementById('draft-name');
    if (nameInput) nameInput.addEventListener('input', e => { ui.draft.name = e.target.value; });
    const pane = bodyEl.querySelector('.editor-pane');
    if (pane && savedTop) pane.scrollTop = savedTop;
  }

  // ==================== SPLIT-RAIL EXERCISE LIBRARY (Left Vertical Body Parts + Right Equipment Groups) ====================
  function groupedMatches(part, query, library) {
    const q = (query || '').trim().toLowerCase();
    const matched = [];
    const allowed = GYMS.filter(GYMS.current(ui.model.personal));
    const all = customList.length ? customList.concat(LIST) : LIST;
    for (let i = 0; i < all.length; i++) {
      const ex = all[i];
      if (!allowed(ex) || (library && !T.search.filter(ex))) continue;
      if (part !== '全部' && ex.p !== part) continue;
      if (q && !(ex.n.toLowerCase().includes(q) || ex.en.toLowerCase().includes(q) || ex.p.includes(q) || ex.e.includes(q) || ex.t.includes(q) || T.search.matches(ex,q) || MUSCLES.matches(ex, q))) continue;
      matched.push(ex);
    }
    if (library) T.search.sort(matched);
    const groups = Object.create(null);
    for (let i = 0; i < EQUIPS.length; i++) groups[EQUIPS[i]] = [];
    for (let i = 0; i < matched.length; i++) {
      const g = groups[matched[i].e] || groups['其他'];
      g.push(matched[i]);
    }
    return { matched, groups };
  }

  /** The way out when the catalog has no match: name it yourself, filed under a part and equipment. */
  function customEntryHtml(query, empty) {
    const q = (query || '').trim();
    return '<div class="custom-entry' + (empty ? ' empty' : '') + '">' +
      '<span>' + (empty ? '没有找到「' + esc(q) + '」' : '没找到想要的动作？') + '</span>' +
      '<button type="button" class="btn btn-sm btn-accent-soft" data-act="newCustomEx">＋ 自定义动作</button></div>';
  }

  /** First thing under 全部: add an exercise the catalog does not have. */
  function customTopHtml() {
    return '<button type="button" class="custom-top" data-act="newCustomEx"><b>＋</b>' +
      '<span><span class="custom-top-title">添加自定义动作</span><small>动作库里没有的，自己命名、选部位和器械</small></span></button>';
  }

  function buildGroupedListHtml(part, query, limit, itemAct) {
    const { matched, groups } = groupedMatches(part, query, itemAct === 'exDetail');
    const filter = itemAct === 'exDetail' && T.search.mode;
    if (filter && !matched.length) {
      const tip = filter === 'fav' ? '这里还没有匹配的收藏。可在动作详情里收藏。' : '这里还没有匹配的训练记录。完成并保存训练后再来看看。';
      return '<div class="custom-entry empty">' + tip + T.btn('filter','查看全部动作','all') + '</div>';
    }
    if (!matched.length && GYMS.current(ui.model.personal)) {
      return '<div class="custom-entry empty">当前场地没有匹配动作<button type="button" class="btn btn-sm" data-act="openGyms">切换场地或查看全部</button></div>';
    }
    if (!matched.length) return customEntryHtml(query, true);

    let rendered = 0;
    let html = !filter && !GYMS.current(ui.model.personal) && part === '全部' && !(query || '').trim() ? customTopHtml() : '';
    for (let i = 0; i < EQUIPS.length; i++) {
      const eq = EQUIPS[i];
      const items = groups[eq];
      if (!items.length) continue;
      if (rendered >= limit) break;
      const slice = items.slice(0, limit - rendered);
      rendered += slice.length;
      html += '<section class="equip-group" data-equip="' + eq + '"><div class="equip-head"><span>' + eq +
        '</span><span class="equip-count tabular">' + items.length + '</span></div>';
      html += '<div class="lib-grid">';
      for (let j = 0; j < slice.length; j++) {
        const ex = slice[j];
        html +=
          '<button type="button" class="lib-item" data-act="' + itemAct + '" data-key="' + esc(ex.k) +
            '"><span aria-hidden="true">' + gifHtml(ex.k, 'gif-grid') + '</span>' +
            '<span class="lib-item-name">' + esc(ex.n) + '</span>' + MUSCLES.line(ex, esc, true) + (ex.custom ? '<span class="custom-badge">自定义</span>' : '') + '</button>';
      }
      html += '</div></section>';
    }

    // Scrolling near the end loads the next page by itself; the button stays for a tap.
    if (matched.length > rendered) {
      html += '<button type="button" class="btn btn-sm btn-ghost lib-more" data-act="loadMoreLib">继续加载（还有 ' + (matched.length - rendered) + ' 个）</button>';
    } else if (!filter && !GYMS.current(ui.model.personal)) {
      html += customEntryHtml(query, false);
    }
    return html;
  }

  // Right-edge index of the equipment groups: slide a finger along it to jump between groups.
  const EQUIP_MARK = { 杠铃: '杠', 哑铃: '哑', 绳索: '绳', 固定器械: '器', 自重: '自', 其他: '其' };

  function equipIndexHtml(target, part, query) {
    const { groups } = groupedMatches(part, query, target === 'lib-right');
    const present = EQUIPS.filter(eq => groups[eq].length);
    return '<nav class="equip-index' + (present.length < 2 ? ' hidden' : '') + '" data-target="' + target + '" aria-label="器械快速定位">' +
      present.map((eq, i) => '<button type="button" class="equip-mark' + (i === 0 ? ' on' : '') + '" data-equip="' + eq + '" aria-label="' + eq + '">' + EQUIP_MARK[eq] + '</button>').join('') +
      '<span class="equip-bubble hidden" aria-hidden="true"></span></nav>';
  }

  /** The list state behind a grouped list: the library tab or the exercise picker. */
  function groupedState(target) {
    if (target === 'pick-right') return ui.overlay && ui.overlay.type === 'picker' ? { s: ui.overlay, part: 'part', query: 'query', limit: 'limit', act: 'chooseEx' } : null;
    return { s: ui, part: 'libPart', query: 'libQuery', limit: 'libLimit', act: 'exDetail' };
  }

  /** Redraws a grouped list and its index; `top` scrolls back to the first group. */
  function fillGrouped(target, top) {
    const box = document.getElementById(target), st = groupedState(target);
    if (!box || !st) return;
    box.innerHTML = buildGroupedListHtml(st.s[st.part], st.s[st.query], st.s[st.limit], st.act);
    const index = box.parentElement && box.parentElement.querySelector('.equip-index');
    if (index) index.outerHTML = equipIndexHtml(target, st.s[st.part], st.s[st.query]);
    if (top) box.scrollTop = 0;
    markEquip(box);
  }

  function jumpToEquip(index, eq) {
    const target = index.dataset.target, box = document.getElementById(target), st = groupedState(target);
    if (!box || !st) return;
    let section = box.querySelector('.equip-group[data-equip="' + eq + '"]');
    if (!section) { // not drawn yet: draw everything up to and including that group
      const { groups } = groupedMatches(st.s[st.part], st.s[st.query], target === 'lib-right');
      let need = 0;
      for (const name of EQUIPS) { need += groups[name].length; if (name === eq) break; }
      st.s[st.limit] = Math.max(st.s[st.limit], need);
      box.innerHTML = buildGroupedListHtml(st.s[st.part], st.s[st.query], st.s[st.limit], st.act);
      section = box.querySelector('.equip-group[data-equip="' + eq + '"]');
    }
    if (section) box.scrollTop += section.getBoundingClientRect().top - box.getBoundingClientRect().top;
    const bubble = index.querySelector('.equip-bubble');
    if (bubble && equipDrag?.index === index) { bubble.textContent = eq; bubble.classList.remove('hidden'); }
    markEquip(box, eq);
  }

  /** Highlights the group at the top of the list. */
  function markEquip(box, forced) {
    const index = box.parentElement && box.parentElement.querySelector('.equip-index');
    if (!index) return;
    let current = forced;
    if (!current) {
      const top = box.getBoundingClientRect().top + 4;
      for (const section of box.querySelectorAll('.equip-group')) {
        if (section.getBoundingClientRect().top <= top || !current) current = section.dataset.equip;
        if (section.getBoundingClientRect().top > top) break;
      }
    }
    index.querySelectorAll('.equip-mark').forEach(mark => mark.classList.toggle('on', mark.dataset.equip === current));
  }

  let equipDrag = null;
  function equipAt(x, y) {
    const el = document.elementFromPoint(x, y);
    return el && el.closest ? el.closest('.equip-mark') : null;
  }
  document.addEventListener('pointerdown', e => {
    const index = e.target.closest && e.target.closest('.equip-index');
    if (!index || !e.isPrimary || e.button !== 0) return;
    e.preventDefault();
    equipDrag = { index, id: e.pointerId, last: '' };
    try { index.setPointerCapture(e.pointerId); } catch (ignored) { /* synthetic events have no active pointer */ }
    const mark = equipAt(e.clientX, e.clientY);
    if (mark) { equipDrag.last = mark.dataset.equip; jumpToEquip(index, mark.dataset.equip); }
  });
  document.addEventListener('pointermove', e => {
    if (!equipDrag || e.pointerId !== equipDrag.id) return;
    const rect = equipDrag.index.getBoundingClientRect();
    // Keep tracking when the finger drifts sideways off the narrow strip.
    const mark = equipAt(rect.left + rect.width / 2, Math.min(rect.bottom - 2, Math.max(rect.top + 2, e.clientY)));
    if (mark && mark.dataset.equip !== equipDrag.last) {
      equipDrag.last = mark.dataset.equip;
      jumpToEquip(equipDrag.index, mark.dataset.equip);
      if (navigator.vibrate) try { navigator.vibrate(8); } catch (ignored) { /* optional */ }
    }
  });
  function endEquipDrag(e) {
    if (!equipDrag || e.pointerId !== equipDrag.id) return;
    const bubble = equipDrag.index.querySelector('.equip-bubble');
    if (bubble) bubble.classList.add('hidden');
    equipDrag = null;
  }
  document.addEventListener('pointerup', endEquipDrag);
  document.addEventListener('pointercancel', endEquipDrag);
  document.addEventListener('lostpointercapture', e => {
    if (e.target === equipDrag?.index || !equipDrag?.index.isConnected) endEquipDrag(e);
  });
  document.addEventListener('click', e => {
    const mark = e.detail === 0 && e.target.closest('.equip-mark');
    if (mark) jumpToEquip(mark.parentElement, mark.dataset.equip);
  });
  function loadMore(target) {
    const st = groupedState(target);
    if (!st) return;
    st.s[st.limit] += PAGE_SIZE;
    fillGrouped(target, false);
  }
  document.addEventListener('scroll', e => {
    const box = e.target;
    if (!box || (box.id !== 'lib-right' && box.id !== 'pick-right')) return;
    if (equipDrag?.index.isConnected) return;
    markEquip(box);
    if (box.scrollTop + box.clientHeight > box.scrollHeight - 600 && box.querySelector('.lib-more')) loadMore(box.id);
  }, true);

  /** Set numbers for a list of sets: warm-ups read 热, the rest count 1, 2, 3… */
  function setLabels(sets, typeOf, sideOf) {
    let n = 0;
    return sets.map(s => {
      if (typeOf(s) === 'warmup') return '热';
      const side = sideOf ? sideOf(s) : '';
      if (side === 'R') {
        if (n === 0) n = 1;
        return n + 'R';
      }
      n++;
      return side === 'L' ? n + 'L' : String(n);
    });
  }

  function profileLogs() {
    return (ui.model.logs || []).map(line => '<div>' + esc(line) + '</div>').join('') || '暂无诊断日志';
  }

  function bodyFields() {
    const fields = (ui.model.personal.fields || []).filter(key => Object.hasOwn(BODY_METRICS, key) && !BASE_METRICS.includes(key));
    return BASE_METRICS.concat(fields);
  }

  function metricValue(value) { return value > 0 ? String(Math.round(value * 10) / 10) : ''; }

  function metricInput(key, value) {
    const m = BODY_METRICS[key];
    return '<label class="profile-field">' + m.label + ' (' + m.unit + ')<input data-metric="' + key +
      '" type="number" inputmode="decimal" min="' + m.min + '" max="' + m.max + '" step="0.1" value="' + esc(metricValue(value)) + '"></label>';
  }

  function measurements() {
    return (ui.model.personal.measurements || []).slice().sort((a, b) => a.day.localeCompare(b.day));
  }

  // Recorded keys of one entry: the enabled fields first, then anything recorded before a field was switched off.
  function entryMetrics(row) {
    const keys = bodyFields();
    Object.keys(BODY_METRICS).forEach(key => { if (!keys.includes(key) && row[key] > 0) keys.push(key); });
    return keys;
  }

  function subPageHeader(title) {
    return '<header class="active-header"><div class="active-bar">' +
      '<button type="button" class="icon-btn" data-act="profileBack" aria-label="返回">‹</button>' +
      '<div class="active-center"><div class="active-name">' + title + '</div></div>' +
      '<span class="icon-spacer"></span></div></header>';
  }

  function menuRow(act, title, detail) {
    return '<button type="button" class="menu-row" data-act="' + act + '"><span class="menu-title">' + title + '</span>' +
      '<span class="menu-detail">' + (detail ? esc(detail) : '') + '</span>' +
      '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M9 6l6 6-6 6"/></svg></button>';
  }

  function infoRow(label, value, id) {
    return '<div class="info-row"><span>' + label + '</span><b' + (id ? ' id="' + id + '"' : '') + '>' + esc(value) + '</b></div>';
  }

  function renderAboutPage() {
    const app = ui.model.app || {};
    if (app.localOnly) {
      bodyEl.innerHTML = subPageHeader('关于') + '<div class="scroll-pane profile-pane">' +
        T.html('tutorials') +
        '<section class="card profile-card info-list">' +
        infoRow('来硬的', app.version) + infoRow('运行环境', app.platform) +
        infoRow('数据存储', '仅保存在本机，清除应用数据会删除记录') +
        infoRow('手表', ui.model.status) + infoRow('动作动图', mediaCountText()) + infoRow('动作资料', window.EXERCISE_DATA_ATTRIBUTION || '—') +
        infoRow('人体图', 'react-native-body-highlighter · MIT · © 2022 ELABBASSI Hicham') +
        '</section><section class="card profile-card"><h2>本次运行日志</h2>' +
        '<div class="log-box diagnostic-log" id="diagnostic-logs">' + profileLogs() + '</div>' +
        '<p class="profile-note">仅显示最近 20 条读写状态，重启后清空。</p>' +
        '</section>'+T.html('about')+'<p class="profile-note">本版本暂不提供完整备份、媒体导入和云同步。请勿用于保存重要记录。</p></div>';
      return;
    }
    bodyEl.innerHTML = subPageHeader('关于') + '<div class="scroll-pane profile-pane">' +
      '<section class="card about-hero"><div class="about-logo">' + (INS && INS.iconSvg ? INS.iconSvg(56) : '来') + '</div><div><div class="about-name">来硬的</div>' +
      '<div class="page-sub">力量训练记录 · 原杠迹</div>' +
      '<div class="about-version tabular">版本 ' + esc(app.version || '—') + (app.code ? ' (' + esc(app.code) + ')' : '') + '</div></div></section>' +
      T.html('tutorials') +
      '<section class="card profile-card info-list">' +
      infoRow('手表端', 'Vela 快应用 ' + WATCH_VERSION) +
      infoRow('适配手表', WATCH_DEVICES) +
      infoRow('应用包名', app.package || 'com.strengthvela.training') +
      infoRow('本机系统', app.android ? 'Android ' + app.android + ' (API ' + app.sdk + ')' : '—') +
      infoRow('数据存储', '训练与身体记录默认保存在本机。主动开启 ChatGPT 同步会上传不含昵称和健身房的备份。WebDAV 加密快照含昵称和身体资料。其他模型只接收你确认的提示词。照片不进入备份。') +
      infoRow('动作资料', window.EXERCISE_DATA_ATTRIBUTION || '—') +
      infoRow('动作动图', mediaCountText()) +
      infoRow('人体图', 'react-native-body-highlighter · MIT · © 2022 ELABBASSI Hicham') + '</section>' +
      '<section class="card profile-card"><h2>手表</h2>' +
      '<p class="profile-note">首次使用或手表连不上时，先授权来硬的访问手表，再到小米运动健康确认手表在线。</p>' +
      (app.android ? '<p class="profile-note">两端打开来硬的，训练空闲时手表按手机顺序缓存最多 8 套完整模板。看到已缓存数量后，可在手表选「独立训练」。重新连接后，已保存的训练会传回手机历史。</p>' : '') +
      '<div class="profile-actions"><button type="button" class="btn btn-sm" data-act="bridge" data-cmd="authorize">手表授权</button>' +
      '<button type="button" class="btn btn-sm" data-act="bridge" data-cmd="companion">打开小米运动健康</button></div></section>' +
      '<section class="card profile-card"><h2>安卓手表 · 实验</h2>' +
      '<p class="profile-note">仅限已配对且支持经典蓝牙的测试设备。先在来硬的腕上点「连接手机」，再选择手表。手机应用进程重启后恢复小米联动。</p>' +
      '<div class="profile-actions"><button type="button" class="btn btn-sm" data-act="bridge" data-cmd="androidWatch">连接安卓表</button>' +
      '<button type="button" class="btn btn-sm" data-act="bridge" data-cmd="xiaomiWatch">切回小米手表</button></div></section>' +
      '<section class="card profile-card"><h2>数据备份</h2>' +
      '<p class="profile-note">把训练记录、计划、自定义动作、健身房和身体记录导出为一个 JSON 文件。恢复时只补充本机没有的记录，不会覆盖现有数据。</p>' +
      '<div class="profile-actions"><button type="button" class="btn" data-act="bridge" data-cmd="exportData">导出备份</button>' +
      '<button type="button" class="btn" data-act="bridge" data-cmd="importData">从备份恢复</button></div></section>' +
      '<section class="card menu-card">' +
      menuRow('openDiagnostics', '诊断日志', ui.model.status) +
      menuRow('liveUpdateSettings', '实时动态设置', '') + '</section>' +
      T.html('about') +
      '<p class="profile-note about-foot">来硬的仅用于记录训练，不提供医疗建议。</p></div>';
  }

  function renderDiagnosticsPage() {
    bodyEl.innerHTML = subPageHeader('诊断日志') + '<div class="scroll-pane profile-pane">' +
      '<section class="card profile-card"><h2>状态</h2>' +
      infoRow('手表连接', ui.model.status, 'diagnostic-status') +
      infoRow('超级岛', ui.model.islandStatus, 'island-status') +
      infoRow('后台运行', ui.model.backgroundStatus, 'background-status') + '</section>' +
      '<section class="card profile-card"><h2>日志</h2><div class="log-box diagnostic-log" id="diagnostic-logs">' + profileLogs() + '</div>' +
      '<div class="profile-actions"><button type="button" class="btn" data-act="bridge" data-cmd="exportLogs">导出日志</button>' +
      '<button type="button" class="btn" data-act="bridge" data-cmd="liveUpdateSettings">实时动态设置</button>' +
      '<button type="button" class="btn" data-act="bridge" data-cmd="appSettings">应用设置</button></div></section></div>';
  }

  function mediaCountText() {
    return bundledMotions.size ? '内置 ' + bundledMotions.size + ' 项动作演示' : '此构建未包含动图';
  }

  /** Nickname with the body type beside it (the muscle maps draw a male or female figure). */
  function nameAndSexRow(name) {
    const sex = ui.model.personal?.bodySex === 'female' ? 'female' : 'male';
    return '<div class="profile-field full name-sex"><div class="name-sex-labels"><label for="profile-name">昵称</label><span>性别</span></div>' +
      '<div class="name-sex-row"><input id="profile-name" name="name" maxlength="24" value="' + esc(name) + '">' +
      '<div class="ins-seg" title="用于肌肉图">' +
      [['male', '男'], ['female', '女']].map(([id, label]) => '<button type="button" class="ins-seg-btn' + (id === sex ? ' on' : '') +
        '" aria-pressed="' + (id === sex) + '" data-act="setBodySex" data-sex="' + id + '">' + label + '</button>').join('') + '</div></div></div>';
  }

  function syncWhen(ms) {
    const d = new Date(ms), now = new Date();
    const hm = String(d.getHours()).padStart(2, '0') + ':' + String(d.getMinutes()).padStart(2, '0');
    return d.toDateString() === now.toDateString() ? '今天 ' + hm : (d.getMonth() + 1) + '月' + d.getDate() + '日 ' + hm;
  }

  function cloudSyncStatus(c) {
    if (!c.enabled) return c.url ? '自动同步已关闭' : '未开启';
    if (c.lastError) return '上次失败：' + c.lastError + (c.lastErrorAt ? '（' + syncWhen(c.lastErrorAt) + '）' : '');
    if (c.pending) return '等待联网后上传…';
    if (c.lastSuccessAt) return '已同步 ' + c.lastWorkouts + ' 次训练 · ' + syncWhen(c.lastSuccessAt);
    return '已开启，等待首次上传';
  }

  function cloudSyncCard() {
    const c = ui.model.cloudSync || {};
    return '<section class="card profile-card" id="cloud-sync-card"><div class="card-head"><h2>自动同步</h2>' +
      '<button type="button" class="btn btn-sm" data-act="openCloudSync">' + (c.url ? '设置' : '开启') + '</button></div>' +
      '<p class="profile-note">开启后，训练记录、计划和身体记录在变化后自动上传到你自己的「杠迹训练」私有站点，ChatGPT 对话里 @杠迹训练 就能读取。昵称不上传。</p>' +
      '<p class="sync-status' + (c.enabled && c.lastError ? ' warn' : c.enabled ? ' on' : '') + '">' + esc(cloudSyncStatus(c)) + '</p>' +
      (c.enabled ? '<div class="profile-actions"><button type="button" class="btn btn-sm" data-act="bridge" data-cmd="cloudSyncNow">立即同步</button>' +
        '<button type="button" class="btn btn-sm" data-act="bridge" data-cmd="cloudSyncTest">测试连接</button></div>' : '') +
      gptChangesHtml() + '</section>';
  }

  /** The ChatGPT entry on the 我的 page: one line of status, details one tap away. */
  function cloudSyncRow() {
    const c = ui.model.cloudSync || {};
    const detail = !c.enabled ? (c.url ? '已关闭' : '未开启') : c.lastError ? '同步失败' : c.pending ? '等待上传' : '已开启';
    return '<button type="button" class="menu-row" id="cloud-sync-row" data-act="openCloudPage"><span class="menu-title">同步到 ChatGPT</span>' +
      '<span class="menu-detail' + (c.enabled && c.lastError ? ' warn' : '') + '">' + detail + '</span>' +
      '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M9 6l6 6-6 6"/></svg></button>';
  }

  function renderCloudPage() {
    bodyEl.innerHTML = subPageHeader('同步到 ChatGPT') + '<div class="scroll-pane profile-pane">' + cloudSyncCard() + '</div>';
  }

  const GPT_STATUS = { applied: '已写入', failed: '未写入', undone: '已撤销' };

  /** What ChatGPT wrote through the plugin, newest first; an applied change can be undone with a second tap. */
  function gptChangesHtml() {
    const list = ui.model.gptChanges || [];
    if (!list.length) return '';
    const shown = ui.gptAll ? list : list.slice(0, 5);
    return '<div class="gpt-changes"><div class="card-head"><span class="profile-note">ChatGPT 的改动</span>' +
      '<span class="profile-note">手机打开或后台每 15 分钟拉取</span></div>' +
      shown.map(c => '<div class="gpt-row"><div class="gpt-main"><span class="gpt-summary">' + esc(c.summary) + '</span>' +
        '<span class="gpt-meta"><b class="gpt-state ' + esc(c.status) + '">' + (GPT_STATUS[c.status] || '') + '</b> ' + syncWhen(c.at) +
        (c.message ? ' · ' + esc(c.message) : '') + '</span></div>' +
        (c.canUndo ? '<button type="button" class="btn btn-sm' + (ui.gptUndoArm === c.id ? ' btn-danger' : '') + '" data-act="gptUndo" data-id="' +
          esc(c.id) + '">' + (ui.gptUndoArm === c.id ? '确认撤销' : '撤销') + '</button>' : '') + '</div>').join('') +
      (list.length > 5 ? '<button type="button" class="btn btn-ghost btn-sm" data-act="gptAll">' +
        (ui.gptAll ? '收起' : '显示全部 ' + list.length + ' 条') + '</button>' : '') + '</div>';
  }

  function hasHistory(key) {
    return (ui.model.history || []).some(w => (w.kept || []).concat(w.moves || []).some(g => STATS.canonicalKey(g.key) === STATS.canonicalKey(key) && g.sets.some(s => s[3] === 1)));
  }

  function renderPhotosPage() {
    const previous = bodyEl.querySelector('.photo-pane');
    const scroll = previous ? previous.scrollTop : 0;
    bodyEl.innerHTML = PHOTOS.pageHtml(subPageHeader);
    if (previous) bodyEl.querySelector('.photo-pane').scrollTop = scroll;
  }

  function photoWallRow() {
    const n = PHOTOS ? PHOTOS.count() : 0;
    return '<section class="card menu-card">' + menuRow('openPhotos', '照片墙', n ? n + ' 张' : '记录身材变化') + '</section>';
  }

  function renderProfileTab() {
    if (ui.profilePage === 'measurements') {
      bodyEl.innerHTML = subPageHeader('身体记录') + T.html('measurementDetails', measurements());
      return;
    }
    if (ui.profilePage === 'photos' && PHOTOS) return renderPhotosPage();
    if (ui.profilePage === 'about') return renderAboutPage();
    if (ui.profilePage === 'diagnostics') return renderDiagnosticsPage();
    if (ui.profilePage === 'cloud') return renderCloudPage();
    const previous = bodyEl.querySelector('.profile-root');
    const scroll = previous ? previous.scrollTop : 0;
    const info = ui.model.personal || {};
    const latest = info.latest || {};
    const entries = measurements();
    const app = ui.model.app || {};
    bodyEl.innerHTML = '<div class="scroll-pane profile-pane profile-root"><h1 class="page-title">我的</h1>' +
      '<form class="card profile-card" data-form="profile"><div class="card-head"><h2>个人信息</h2>' +
      '<button type="button" class="btn btn-sm" data-act="openBodyFields">自定义记录项</button></div><div class="profile-fields">' +
      nameAndSexRow(info.name) +
      bodyFields().map(key => metricInput(key, latest[key])).join('') + '</div>' +
      '<button class="btn btn-primary" type="submit">保存今日记录</button></form>' +
      T.html('measurementPreview', entries) +
      '<div class="card profile-calcs">' + T.btn('strength','估算 1RM') + T.btn('bodyCalc','FFMI 与能量') + '</div>' +
      T.row(T.html('profile')) +
      '<section class="card menu-card">' + menuRow('openGyms', '我的健身房', GYMS.current(info)?.name || '不限场地') + '</section>' +
      (app.localOnly ? '' : photoWallRow()) +
      '<section class="card menu-card">' +
      '<button type="button" class="menu-row" data-act="openThemes"><span class="menu-title">外观</span>' +
      '<span class="menu-detail">' + (THEMES ? THEMES.swatchBadge(currentTheme()) : '') + '</span>' +
      '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M9 6l6 6-6 6"/></svg></button>' +
      '<button type="button" class="menu-row banter-row" data-act="toggleBanter" role="switch" aria-checked="' + (info.banter === true) + '">' +
        '<span>骚话模式<small>训练时开点玩笑，锁屏和分享照常</small></span>' +
        '<span class="banter-switch" aria-hidden="true"></span></button>' +
      (app.localOnly ? '' : cloudSyncRow()) +
      menuRow('openAbout', '关于来硬的', app.version ? 'v' + app.version : '') + '</section></div>';
    if (previous) bodyEl.querySelector('.profile-root').scrollTop = scroll;
  }

  function renderLibraryTab() {
    const previous = document.getElementById('lib-right');
    const scroll = previous ? previous.scrollTop : 0;
    const search = document.activeElement && document.activeElement.id === 'lib-search' ? document.activeElement : null;
    const caret = search ? [search.selectionStart, search.selectionEnd] : null;
    const rails = PARTS.map(p =>
      '<button type="button" class="rail-btn ' + (ui.libPart === p ? 'active' : '') + '" data-act="libPart" data-part="' + p + '">' + p + '</button>'
    ).join('');

    bodyEl.innerHTML =
      '<div class="lib-shell">' +
        '<div class="lib-top">' +
          '<div class="gym-heading"><h1 class="page-title">动作库</h1>' + GYMS.selector(ui.model.personal, esc) + '</div>' +
          T.html('library') +
          '<div class="search-wrap">' +
            '<svg class="search-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>' +
            '<input id="lib-search" class="search-input" type="search" placeholder="搜索中文/英文动作、肌群或器械…" value="' + esc(ui.libQuery) + '">' +
          '</div>' +
        '</div>' +
        '<div class="lib-split">' +
          '<aside class="muscle-rail">' + rails + '</aside>' +
          '<div id="lib-right" class="lib-right">' + buildGroupedListHtml(ui.libPart, ui.libQuery, ui.libLimit, 'exDetail') + '</div>' +
          equipIndexHtml('lib-right', ui.libPart, ui.libQuery) +
        '</div>' +
      '</div>';

    const input = document.getElementById('lib-search');
    if (input) {
      input.addEventListener('input', e => {
        ui.libQuery = e.target.value;
        ui.libLimit = PAGE_SIZE;
        fillGrouped('lib-right', true);
      });
      if (caret) { input.focus(); try { input.setSelectionRange(caret[0], caret[1]); } catch (ignored) { /* type=search */ } }
    }
    const box = document.getElementById('lib-right');
    if (box && scroll) { box.scrollTop = scroll; markEquip(box); }
  }

  // ==================== CALENDAR HISTORY TAB ====================
  function renderHistoryTab() {
    const y = ui.calYear, m = ui.calMonth;
    const first = new Date(y, m - 1, 1);
    const offset = (first.getDay() + 6) % 7;
    const daysInMonth = new Date(y, m, 0).getDate();
    const prefix = y + '-' + String(m).padStart(2, '0') + '-';

    const byDate = Object.create(null);
    let mCount = 0, mVol = 0, mSets = 0;
    const trainedDays = Object.create(null);

    const hist = ui.model.history || [];
    for (let i = 0; i < hist.length; i++) {
      const rec = hist[i];
      const dk = dateKey(new Date(rec.startedAt || rec.endedAt));
      if (!byDate[dk]) byDate[dk] = [];
      byDate[dk].push(rec);
      if (dk.startsWith(prefix)) {
        trainedDays[dk] = true;
        mVol += calcVolume(rec);
        mSets += calcCounts(rec).done;
      }
    }
    mCount = Object.keys(trainedDays).length;

    let cells = '';
    for (let i = 0; i < offset; i++) cells += '<div></div>';
    for (let d = 1; d <= daysInMonth; d++) {
      const dk = y + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0');
      const recs = byDate[dk];
      const has = !!(recs && recs.length);
      const isSel = dk === ui.selDate;
      const isToday = dk === todayStr;
      const cls = 'cal-cell' + (isSel ? ' selected' : has ? ' trained' : isToday ? ' today' : '');
      const dayMetric = has ? trainingMetric(recs).short : "";
      const planText = has ? shortPlan(recs[0].name) : '';
      cells +=
        '<button type="button" class="' + cls + '" data-act="calDay" data-date="' + dk + '">' +
          '<span class="cal-day-num tabular">' + d + '</span>' +
          (has ? '<span class="cal-plan">' + esc(planText) + '</span><span class="cal-vol tabular">' + dayMetric + '</span>' : '') +
        '</button>';
    }

    const selRecs = byDate[ui.selDate] || [];
    const summaryHtml = selRecs.length
      ? selRecs.map(r => {
          const c = calcCounts(r);
          const durMin = Math.max(1, Math.round(T.elapsed(r) / 60000)), metric = trainingMetric([r]);
          return (
            '<section class="card" style="cursor:pointer;" data-act="historyDetail" data-session="' + esc(r.session) + '">' +
              '<div style="display:flex;align-items:center;justify-content:space-between;gap:12px;">' +
                '<div style="min-width:0;flex:1;">' +
                  '<div style="font-size:16px;font-weight:800;color:var(--ink-strong);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">' + esc(r.name) + '</div>' +
                  '<div class="tabular" style="font-size:12px;color:var(--muted);margin-top:4px;">' + esc(ui.selDate) + ' · ' + durMin + ' 分钟 · ' + c.done + '/' + c.total + ' 组</div>' +
                '</div>' +
                '<div style="display:flex;align-items:center;gap:8px;flex-shrink:0;">' +
                  '<div style="text-align:right;">' +
                    '<div class="tabular" style="font-size:16px;font-weight:800;color:var(--accent);">' + metric.value + '</div>' +
                    '<div style="font-size:11px;color:var(--dim);">总' + metric.label + '</div>' +
                  '</div>' +
                  '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--dim)" stroke-width="2.2" stroke-linecap="round"><path d="M9 6l6 6-6 6"/></svg>' +
                '</div>' +
              '</div>' +
            '</section>'
          );
        }).join('')
      : '<div class="card" style="text-align:center;padding:18px;"><div style="font-size:13px;font-weight:700;color:var(--ink-soft);">' + esc(ui.selDate) + ' · 休息日</div><div style="font-size:12px;color:var(--dim);margin-top:4px;">当天暂无训练记录</div></div>';

    bodyEl.innerHTML =
      '<div class="scroll-pane"><div class="page-pad">' +
        '<div class="page-head">' +
          '<h1 class="page-title">记录</h1>' +
          '<div class="month-nav">' +
            '<button type="button" class="icon-btn" data-act="calPrev" aria-label="上个月">‹</button>' +
            '<span class="tabular">' + y + '年 ' + m + '月</span>' +
            '<button type="button" class="icon-btn" data-act="calNext" aria-label="下个月">›</button>' +
          '</div>' +
        '</div>' +
        (T.recordSeg ? T.recordSeg('calendar') : '') +
        '<div class="cal-stats">' +
          '<div><div class="cal-stat-label">本月打卡</div><div class="cal-stat-val tabular">' + mCount + ' 天</div></div>' +
          '<div><div class="cal-stat-label">本月容量</div><div class="cal-stat-val lime tabular">' + mVol + ' kg</div></div>' +
          '<div><div class="cal-stat-label">完成组数</div><div class="cal-stat-val amber tabular">' + mSets + ' 组</div></div>' +
        '</div>' +
        '<div class="cal-card">' +
          '<div class="cal-weekdays"><span>一</span><span>二</span><span>三</span><span>四</span><span>五</span><span>六</span><span>日</span></div>' +
          '<div class="cal-grid">' + cells + '</div>' +
        '</div>' +
        T.html('history',ui.selDate) +
        '<div class="section-bar"><span>当日记录</span></div>' +
        summaryHtml +
      '</div></div>';
  }

  // ==================== OVERLAYS / SHEETS ====================
  function renderOverlay() {
    const ov = ui.overlay;
    if (!ov) {
      overlayEl.classList.add('hidden');
      overlayEl.innerHTML = '';
      return;
    }
    overlayEl.classList.remove('hidden');

    if (ov.type === 'review') {
      window.GangjiReview.mount(overlayEl, ui.model, BODY_METRICS, esc, bridgeSend, closeOverlay);
      return;
    }
    if (ov.type === 'gyms') {
      const exit = () => { ui.overlay = ov.back; if (ui.overlay) renderOverlay(); else closeOverlay(); };
      GYMS.mount(overlayEl, ui.model.personal, esc, exit, gyms => {
        if (ov.back) { ov.back.equipFilter = ''; ov.back.limit = PAGE_SIZE; }
        if (JSON.stringify(gyms) === JSON.stringify(ui.model.personal.gyms)) return exit();
        ov.saved = exit;
        bridgeSend('saveGyms', { gyms });
      });
      return;
    }

    if (ov.type === 'themes' && THEMES) {
      overlayEl.innerHTML = THEMES.sheetHtml(currentTheme());
      return;
    }

    if (ov.type === 'note') {
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<form class="sheet" data-form="note" data-key="' + esc(ov.key) + '">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head"><div><h3 class="sheet-title">置顶备注</h3><div class="page-sub">' + esc((resolveEx(ov.key) || {}).n || ov.key) + '</div></div>' +
            '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button></div>' +
          '<div class="sheet-body"><textarea class="note-input" name="text" maxlength="200" rows="4" placeholder="如：握距一拳半，下放 3 秒">' + esc(ov.text) + '</textarea>' +
          '<p class="profile-note">每次练这个动作时都能看到。清空后保存即删除。</p></div>' +
          '<button class="btn btn-primary btn-wide" type="submit">保存备注</button>' +
        '</form>';
      return;
    }

    if (ov.type === 'cloudSync') {
      const c = ui.model.cloudSync || {};
      const on = c.url ? !!c.enabled : true;
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<form class="sheet" data-form="cloudSync" autocomplete="off">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head"><h3 class="sheet-title">同步到 ChatGPT</h3><button type="button" class="icon-btn" data-act="closeOverlay">✕</button></div>' +
          '<div class="sheet-body"><div class="profile-fields">' +
            '<label class="profile-field full">服务器地址<input name="url" type="url" inputmode="url" autocapitalize="off" spellcheck="false" maxlength="200" placeholder="https://…" value="' + esc(c.url || '') + '"></label>' +
            '<label class="profile-field full">网关令牌<input name="token" type="password" autocapitalize="off" spellcheck="false" maxlength="4200" placeholder="' + (c.hasToken ? '已保存，留空则不修改' : 'Sites 设置里的 bypass token') + '"></label>' +
            '<label class="profile-field full">上传密钥<input name="key" type="password" autocapitalize="off" spellcheck="false" maxlength="256" placeholder="' + (c.hasKey ? '已保存，留空则不修改' : '插件站点「管理上传密钥」页面生成') + '"></label>' +
          '</div>' +
          '<div class="setting-row"><span>变化后自动上传</span><div class="ins-seg">' +
            [[true, '开'], [false, '关']].map(([v, label]) => '<button type="button" class="ins-seg-btn' + (v === on ? ' on' : '') +
              '" aria-pressed="' + (v === on) + '" data-act="syncEnabled" data-on="' + (v ? 1 : 0) + '">' + label + '</button>').join('') +
          '</div><input type="hidden" name="enabled" value="' + (on ? 1 : 0) + '"></div>' +
          '<label class="setting-row"><span>同步训练设置</span><input type="checkbox" name="shareTraining"'+(c.shareTraining?' checked':'')+'></label>' +
          '<p class="profile-note">可选。允许 ChatGPT 读取和修改场地名称、器械、动作偏好、收藏、排除项、排程、提醒和计划文件夹。关闭后请保持自动上传开启并同步一次，以替换服务器快照。</p>' +
          '<p class="sync-status warn sync-form-error" hidden></p>' +
          '<p class="profile-note">服务器地址是「杠迹训练」私有站点的网址；网关令牌（Sign in with ChatGPT bypass token）在该站点的 Sites 设置中生成；上传密钥在站点的「管理上传密钥」页面生成。两份凭证加密保存在本机，保存后不再显示，更换后需在这里重新填写。关闭同步或清除凭证不会删除服务器上的数据。</p></div>' +
          '<button class="btn btn-primary btn-wide" type="submit">保存</button>' +
          (c.url || c.hasKey || c.hasToken ? '<button type="button" class="btn btn-danger btn-wide" data-act="cloudSyncClear">关闭并清除本机凭证</button>' : '') +
        '</form>';
      return;
    }

    if (ov.type === 'bodyFields') {
      const chips = Object.keys(BODY_METRICS).map(key => {
        const base = BASE_METRICS.includes(key);
        const on = base || ov.fields.includes(key);
        return '<button type="button" class="field-chip' + (on ? ' on' : '') + '"' + (base ? ' disabled' : ' data-act="toggleBodyField" data-key="' + key + '"') +
          ' aria-pressed="' + on + '"><span>' + BODY_METRICS[key].label + '</span><small>' + (base ? '基础项' : BODY_METRICS[key].unit) + '</small></button>';
      }).join('');
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head"><h3 class="sheet-title">自定义记录项</h3><button type="button" class="icon-btn" data-act="closeOverlay">✕</button></div>' +
          '<div class="sheet-body"><p class="profile-note">身高和体重始终记录。打开的项目会出现在个人信息和身体趋势里，关闭不会删除已有数据。</p>' +
          '<div class="field-chips">' + chips + '</div></div>' +
          '<button type="button" class="btn btn-primary btn-wide" data-act="saveBodyFields">保存</button>' +
        '</div>';
      return;
    }

    if (ov.type === 'editMeasurement') {
      const row = measurements().find(entry => entry.day === ov.day);
      if (!row) return closeOverlay();
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<form class="sheet" data-form="measurement" data-day="' + esc(row.day) + '">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head"><div><h3 class="sheet-title">编辑身体记录</h3><div class="page-sub tabular">' + esc(row.day) + '</div></div>' +
            '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button></div>' +
          '<div class="sheet-body"><div class="profile-fields">' + entryMetrics(row).map(key => metricInput(key, row[key])).join('') + '</div>' +
          '<p class="profile-note">清空某一项即删除这一天的该项数据。</p></div>' +
          '<button class="btn btn-primary btn-wide" type="submit">保存修改</button>' +
          '<button type="button" class="btn btn-danger btn-wide" data-act="deleteMeasurement">删除这条记录</button>' +
        '</form>';
      return;
    }

    if (ov.type === 'previewTpl') {
      const tpl = ui.model.templates.find(t => t.id === ov.id);
      if (!tpl) return closeOverlay();
      const rows = (tpl.moves || []).map(m => {
        const ex = resolveEx(m.key);
        const first = m.sets[0] || [0, 0, 0, 0];
        return (
          '<div class="lib-item" data-act="exDetail" data-key="' + esc(m.key) + '">' +
            '<div class="lib-item-main">' +
              gifHtml(m.key, 'gif-md') +
              '<div style="min-width:0;flex:1;">' +
                '<div class="lib-item-name">' + esc(m.name) + '</div>' +
                muscleLabels(ex) +
                '<div class="lib-item-sub tabular">' + (ex ? esc(ex.p + ' · ' + ex.e) + ' · ' : '') + m.sets.length + ' 组 · ' + esc(formatSetBrief(moveMeta(m), first[1], first[2], first[5] || 0)) + '</div>' +
              '</div>' +
            '</div>' +
            '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--dim)" stroke-width="2.2"><path d="M9 6l6 6-6 6"/></svg>' +
          '</div>'
        );
      }).join('');
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head">' +
            '<div><h3 class="sheet-title">' + esc(tpl.name) + '</h3><div class="page-sub tabular">' + tpl.moves.length + ' 个动作 · 休息 ' + (tpl.restSeconds ? tpl.restSeconds + 's' : '关闭') +
              (planVolume(tpl) ? ' · 计划容量 ' + volText(planVolume(tpl)) : '') + '</div></div>' +
            '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button>' +
          '</div>' +
          '<div class="sheet-body">' + rows + '</div>' +
          '<button type="button" class="btn btn-accent-soft btn-wide" data-act="shareTpl" data-id="' + tpl.id + '">复制计划，发给好友</button>' +
          (isActive() ? '' : '<button type="button" class="btn btn-primary btn-wide" style="padding:13px;" data-act="startTpl" data-id="' + tpl.id + '">开始本次训练</button>') +
        '</div>';
      return;
    }

    if (ov.type === 'customEx') {
      const seg = (act, list, value) => '<div class="custom-seg">' + list.map(item =>
        '<button type="button" class="chip-btn' + (item === value ? ' on' : '') + '" aria-pressed="' + (item === value) +
        '" data-act="' + act + '" data-val="' + item + '">' + item + '</button>').join('') + '</div>';
      const curLog = ov.log || 'weight_reps';
      const logSeg = '<div class="custom-seg">' + LOG_OPTIONS.map(o =>
        '<button type="button" class="chip-btn' + (o.log === curLog ? ' on' : '') + '" aria-pressed="' + (o.log === curLog) +
        '" data-act="customLog" data-val="' + o.log + '">' + o.label + '</button>').join('') + '</div>';
      const returns = ov.back || ov.detail;
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="' + (returns ? 'customBack' : 'closeOverlay') + '"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head"><h3 class="sheet-title">' + (ov.edit ? '编辑自定义动作' : '自定义动作') + '</h3>' +
            (returns ? '<button type="button" class="icon-btn" data-act="customBack" aria-label="返回">‹</button>'
              : '<button type="button" class="icon-btn" data-act="closeOverlay" aria-label="关闭">✕</button>') + '</div>' +
          '<div class="sheet-body custom-form">' +
            '<label class="profile-field full">动作名称<input id="custom-name" maxlength="30" placeholder="例如：绳索单臂反向飞鸟" value="' + esc(ov.name) + '"></label>' +
            '<div class="custom-label">部位</div>' + seg('customPart', PARTS.slice(1), ov.part) +
            '<div class="custom-label">器械</div>' + seg('customEquip', EQUIPS, ov.equip) +
            '<div class="custom-label">记录方式</div>' + logSeg +
            '<p class="profile-note">' + (ov.edit ? '改名后，计划里的这个动作一起改名；已完成的训练记录保留当时的名字。'
              : '保存后出现在动作库对应部位和器械分组里，可以加入训练和计划。在动作详情里可以添加图片、动图或视频。') + '</p>' +
            (ov.error ? '<p class="form-error">' + esc(ov.error) + '</p>' : '') +
          '</div>' +
          '<button type="button" class="btn btn-primary btn-wide" data-act="saveCustomEx">' + (ov.back ? '保存并添加' : '保存') + '</button>' +
        '</div>';
      return;
    }

    if (ov.type === 'customMedia') {
      const ex = resolveEx(ov.key);
      if (!ex) return closeOverlay();
      const has = !!customMedia[ex.k];
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="customMediaBack"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head"><h3 class="sheet-title">' + (has ? '更换' : '添加') + '动作演示</h3>' +
            '<button type="button" class="icon-btn" data-act="customMediaBack" aria-label="返回">‹</button></div>' +
          '<div class="sheet-body">' +
            '<div class="media-actions">' +
              '<button type="button" class="btn btn-wide" data-act="customMediaSource" data-src="customMediaPick" data-key="' + esc(ex.k) + '">从相册选择<small>图片、GIF 或视频</small></button>' +
              '<button type="button" class="btn btn-wide" data-act="customMediaSource" data-src="customMediaPhoto" data-key="' + esc(ex.k) + '">拍照</button>' +
              '<button type="button" class="btn btn-wide" data-act="customMediaSource" data-src="customMediaVideo" data-key="' + esc(ex.k) + '">录一段视频<small>最长 30 秒</small></button>' +
              (has ? '<button type="button" class="btn btn-ghost btn-wide" data-act="customMediaRemove" data-key="' + esc(ex.k) + '">移除当前演示</button>' : '') +
            '</div>' +
            '<p class="profile-note">视频和 GIF 会统一转成循环播放的 MP4（最长 30 秒，不带声音），照片存成 JPEG 并去掉拍摄地点等信息。只保存在这台手机上，不进数据备份，也不会同步到 ChatGPT。</p>' +
          '</div>' +
        '</div>';
      return;
    }

    if (ov.type === 'exDetail') {
      const ex = resolveEx(ov.key);
      if (!ex) return closeOverlay();
      const steps = (ex.s || []).map((st, idx) =>
        '<div class="step-row"><span class="step-num">0' + (idx + 1) + '</span><span>' + esc(st) + '</span></div>'
      ).join('');
      const tips = (ex.tp || []).map(t => '<div class="step-row"><span class="step-num">·</span><span>' + esc(t) + '</span></div>').join('');
      const canAdd = ui.mode === 'tabs' && (ui.tab === 'library' || ui.tab === 'analysis');
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head">' +
            '<div style="min-width:0;"><h3 class="sheet-title">' + esc(ex.n) + '</h3><div class="page-sub">' + esc(ex.p + ' · ' + ex.e + (ex.custom ? ' · ' + ex.t : '')) + '</div></div>' +
            '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button>' +
          '</div>' +
          '<div class="sheet-body">' +
            T.html('detail',ex) +
            muscleDetail(ex) +
            (ex.custom ? customStage(ex) : '<div class="detail-stage">' +
              gifHtml(ex.k, 'gif-lg') +
              demos.controls(ex.k, GYMS.current(ui.model?.personal)) +
              (demos.has(ex.k) ? '<div class="motion-caption">来硬的 · 动作演示预览，部分画面仍在校对</div>' : '') +
            '</div>') +
            (steps ? '<div class="step-list"><div style="font-size:12px;font-weight:800;color:var(--accent);">动作要领</div>' + steps + '</div>' : '') +
            (tips ? '<div class="step-list"><div style="font-size:12px;font-weight:800;color:var(--accent);">注意事项</div>' + tips + '</div>' : '') +
          '</div>' +
          (hasHistory(ex.k) ? '<button type="button" class="btn btn-accent-soft btn-wide" data-act="insExercise" data-key="' + esc(ex.k) + '">纪录与变化曲线</button>' : '') +
          (canAdd ? '<button type="button" class="btn btn-primary btn-wide" style="padding:13px;" data-act="addFromDetail" data-key="' + esc(ex.k) + '">' + (isActive() ? '＋ 加入当前训练（4 组）' : '以此动作开始训练') + '</button>' : '') +
          (ex.custom ? '<button type="button" class="btn btn-wide" data-act="editCustomEx" data-key="' + esc(ex.k) + '">修改名称和类别</button>' : '') +
          (ex.custom && canAdd && ui.tab === 'library' ? '<button type="button" class="btn btn-ghost btn-wide" data-act="deleteCustomEx" data-key="' + esc(ex.k) + '">删除这个自定义动作</button>' : '') +
        '</div>';
      return;
    }

    if (ov.type === 'moveMenu') {
      const isDraft = ov.target === 'draft';
      const w = isDraft ? null : ui.model.workout;
      const g = isDraft ? (ui.draft && ui.draft.moves[ov.gi]) : (w && w.moves[ov.gi]);
      if (!g) return closeOverlay();
      const ex = resolveEx(g.key);
      const meta = moveMeta(g);
      const pref = exercisePref(g.key);
      const splitNow = isDraft ? g.sets.some(s => s[6]) : isSplitGroup(w, g);
      const showLoad = canToggleLoad(ex, meta);
      const showSplit = meta.sides === 'single';
      const showTimeW = meta.log === 'time' && ((ex && ex.ld === 'added') || meta.load === 'added');
      const twOn = hasTimeWeight(g, meta);
      const notes = ui.model.personal?.notes || {};
      const note = notes[STATS.storedKey(notes, g.key)] || '';
      const loadOptA = ex && ex.ld === 'one'
        ? { val: 'one', title: '单只重量', sub: '单手使用一只（容量×1）' }
        : { val: 'per_hand', title: '每只重量', sub: '记录单手重量（容量×2）' };
      const loadOptB = { val: 'total', title: '总重', sub: '记录两只合计或总负荷（容量×1）' };
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head">' +
            '<div style="min-width:0;"><h3 class="sheet-title">' + esc(g.name) + '</h3><div class="page-sub">记录设置 · 偏好仅影响本次和之后的新训练</div></div>' +
            '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button>' +
          '</div>' +
          '<div class="sheet-body">' +
            (showLoad
              ? '<div class="move-menu-group"><div class="move-menu-label">计重口径（本动作）</div><div class="move-menu-opts">' +
                  '<button type="button" class="move-opt-btn' + (meta.load === loadOptA.val ? ' on' : '') + '" data-act="moveSetLoad" data-val="' + loadOptA.val + '">' +
                    '<b>' + loadOptA.title + '</b><small>' + loadOptA.sub + '</small></button>' +
                  '<button type="button" class="move-opt-btn' + (meta.load === loadOptB.val ? ' on' : '') + '" data-act="moveSetLoad" data-val="' + loadOptB.val + '">' +
                    '<b>' + loadOptB.title + '</b><small>' + loadOptB.sub + '</small></button>' +
                '</div></div>'
              : '') +
            (showSplit
              ? '<div class="move-menu-group"><div class="move-menu-label">单侧记录方式</div><div class="move-menu-opts">' +
                  '<button type="button" class="move-opt-btn' + (!splitNow ? ' on' : '') + '" data-act="moveSetSplit" data-val="0">' +
                    '<b>合组记每侧</b><small>填单侧次数，容量自动×2</small></button>' +
                  '<button type="button" class="move-opt-btn' + (splitNow ? ' on' : '') + '" data-act="moveSetSplit" data-val="1">' +
                    '<b>左右分开记 (L/R)</b><small>左做完直接换右，可记不同重量/次数</small></button>' +
                '</div></div>'
              : '') +
            (showTimeW
              ? '<div class="move-menu-group"><div class="move-menu-label">附加负重列</div><div class="move-menu-opts">' +
                  '<button type="button" class="move-opt-btn' + (!twOn ? ' on' : '') + '" data-act="moveSetTimeWeight" data-val="0">' +
                    '<b>纯计时</b><small>隐藏负重列，界面更简洁</small></button>' +
                  '<button type="button" class="move-opt-btn' + (twOn ? ' on' : '') + '" data-act="moveSetTimeWeight" data-val="1">' +
                    '<b>显示附加 (+kg)</b><small>记录额外负重（如负重平板支撑）</small></button>' +
                '</div></div>'
              : '') +
            '<div class="move-menu-group">' +
              '<div class="move-menu-label">置顶备注</div>' +
              '<button type="button" class="btn btn-wide" data-act="moveOpenNote" data-key="' + esc(g.key) + '">' + (note ? esc(note.slice(0, 28)) : '＋ 添加置顶动作备注') + '</button>' +
            '</div>' +
          '</div>' +
        '</div>';
      return;
    }

    if (ov.type === 'keypad') {
      const f = ov.field;
      const log = ov.log || 'weight_reps';
      const isW = f === 'weight', isT = f === 'time', isD = f === 'distance';
      const fields = ov.fields || ['weight', 'reps'];
      const otherField = fields.length > 1 ? fields.find(x => x !== f) : null;
      const otherLabel = otherField === 'weight' ? '切到重量' : otherField === 'time' ? '切到时长' : otherField === 'distance' ? '切到距离' : '切到次数';
      const steps = isW ? [-2.5, -0.5, 0.5, 2.5]
        : isT ? [-30, -10, 10, 30]
        : isD ? (ov.unit === 'km' ? [-1, -0.5, 0.5, 1] : [-50, -10, 10, 50])
        : [-2, -1, 1, 2];
      const stepLabel = s => {
        const sign = s > 0 ? '+' + s : String(s);
        return isT ? sign + 's' : sign;
      };
      const keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', isT ? ':' : (isW || (isD && ov.unit === 'km') ? '.' : '00'), '0', '⌫'];
      const unitHtml = isW
        ? '<span style="font-size:14px;color:var(--muted);">' + (log === 'bw_reps' ? '+kg' : log === 'assisted_reps' ? '−kg 辅助' : ov.load === 'per_hand' ? 'kg/只' : ov.load === 'one' ? 'kg(单只)' : 'kg') + '</span>'
        : isT ? '<span style="font-size:14px;color:var(--muted);">分:秒</span>'
        : isD ? '<span class="keypad-unit-seg">' +
            '<button type="button" class="keypad-unit-btn' + (ov.unit === 'km' ? ' on' : '') + '" data-act="padUnit" data-unit="km">km</button>' +
            '<button type="button" class="keypad-unit-btn' + (ov.unit === 'm' ? ' on' : '') + '" data-act="padUnit" data-unit="m">m</button>' +
          '</span>'
        : '<span style="font-size:14px;color:var(--muted);">' + (!ov.side && (ov.sides === 'single' || ov.sides === 'alternating') ? '次/侧' : '次') + '</span>';
      let hint = '';
      if (isW && ov.load === 'per_hand') hint = '输入每只重量，统计总容量时自动 ×2';
      else if (isW && ov.load === 'one') hint = '输入单只器械重量';
      else if (!isW && ov.side) hint = '正在记录' + (ov.side === 'L' ? '左侧 (L)' : '右侧 (R)');
      else if (!isW && (ov.sides === 'single' || ov.sides === 'alternating')) hint = '输入每侧数值，统计总容量时自动 ×2';
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-head keypad-head">' +
            '<div class="keypad-title">' +
              '<div class="page-sub">' + esc(ov.title) + '</div>' +
              '<div class="keypad-val tabular">' + esc(ov.text || '0') + ' ' + unitHtml + '</div>' +
              (hint ? '<div class="keypad-hint">' + esc(hint) + '</div>' : '') +
            '</div>' +
            '<div class="keypad-head-actions">' +
              (isW ? T.html('pad',ov) : '') +
              (otherField ? '<button type="button" class="btn btn-sm" data-act="padSwitch">' + otherLabel + '</button>' : '') +
              '<button type="button" class="btn btn-primary btn-sm" data-act="padCommit">完成</button>' +
            '</div>' +
          '</div>' +
          '<div class="keypad-steps">' +
            steps.map(s => '<button type="button" class="btn btn-sm tabular" data-act="padStep" data-val="' + s + '">' + stepLabel(s) + '</button>').join('') +
          '</div>' +
          fillButtons(ov) +
          '<div class="keypad-grid">' +
            keys.map(k => '<button type="button" class="key-btn tabular" data-act="padKey" data-val="' + k + '">' + k + '</button>').join('') +
          '</div>' +
        '</div>';
      return;
    }

    if (ov.type === 'picker') {
      const isRep = ov.mode === 'replace' || ov.mode === 'draftReplace';
      const repList = ov.mode === 'replace' ? (ui.model.workout && ui.model.workout.moves) : ov.mode === 'draftReplace' ? (ui.draft && ui.draft.moves) : null;
      const repMove = isRep && repList ? repList[ov.gi] : null;
      const repSource = repMove ? resolveEx(repMove.key) : null;
      const repExclude = isRep && repList ? repList.filter((m, idx) => idx !== ov.gi && m && m.key).map(m => m.key) : [];
      const qTrim = (ov.query || '').trim();
      const showRecs = !!(isRep && repMove && !ov.showAll && !qTrim && STATS && STATS.recommendReplacements);

      // Body part first (the source's own part leads and is the default), then equipment.
      const srcPart = repSource && PARTS.includes(repSource.p) ? repSource.p : '';
      ov.srcPart = srcPart;
      const recPart = ov.recPart || srcPart || '全部';
      const partBtn = p => '<button type="button" class="replace-chip' + (recPart === p ? ' on' : '') +
        '" data-act="pickRecPart" data-part="' + esc(p) + '">' + esc(p === srcPart ? p + ' · 当前' : p === '全部' ? '全部部位' : p) + '</button>';
      const chipBtn = (val, label) => '<button type="button" class="replace-chip' + ((ov.equipFilter || '') === val ? ' on' : '') +
        '" data-act="pickEquip" data-equip="' + esc(val) + '">' + esc(label) + '</button>';
      const chipsHtml = showRecs
        ? '<div class="replace-chips replace-parts">' +
            (srcPart ? partBtn(srcPart) : '') + PARTS.filter(p => p !== srcPart).map(partBtn).join('') +
          '</div>' +
          '<div class="replace-chips">' +
            chipBtn('', '全部器械') +
            (repSource && repSource.e ? chipBtn('other', '换器械') : '') +
            EQUIPS.map(eq => chipBtn(eq, eq)).join('') +
          '</div>'
        : '';

      let bodyHtml = '';
      if (showRecs) {
        // Keep the source for similarity even if this gym cannot perform it.
        const allowed = GYMS.filter(GYMS.current(ui.model.personal));
        const recs = STATS.recommendReplacements(repSource?.k || repMove.key, {
          catalog: LIST.concat(customList).filter(ex => ex === repSource || allowed(ex)),
          history: ui.model.history || [],
          excludeKeys: repExclude,
          equipFilter: ov.equipFilter || '',
          part: ov.recPart || '',
          limit: 12
        });
        const itemsHtml = recs.length ? recs.map(r => {
          const ex = r.ex;
          const targetPrefix = '主练' + ex.t + ' · ';
          const reason = !ex.custom && r.reason.startsWith(targetPrefix) ? r.reason.slice(targetPrefix.length) : r.reason;
          let lastNote = '';
          if (r.last) {
            const lm = { log: r.last.log || (ex.lt || 'weight_reps'), load: r.last.load || (ex.ld || 'total'), sides: r.last.sides || (ex.sd || 'both') };
            const lw = Math.round((r.last.weight || 0) * 10);
            const prefix = lm.load === 'per_hand' ? '每只' : lm.load === 'one' ? '单只' : '';
            lastNote = ' · 上次 ' + prefix + formatSetBrief(lm, lw, r.last.reps || 0, r.last.distance || 0);
          }
          return (
            '<button type="button" class="replace-item" data-act="chooseEx" data-key="' + esc(ex.k) + '">' +
              '<div class="replace-item-main">' +
                gifHtml(ex.k, 'gif-md') +
                '<div class="replace-item-info">' +
                  '<div class="replace-item-top">' +
                    '<span class="replace-item-name">' + esc(ex.n) + '</span>' +
                    (r.recent ? '<span class="replace-recent-badge">最近练过</span>' : '') +
                  '</div>' +
                  muscleLabels(ex) +
                  '<div class="replace-item-reason tabular">' + esc(reason + lastNote) + '</div>' +
                '</div>' +
              '</div>' +
              '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--dim)" stroke-width="2.2"><path d="M9 6l6 6-6 6"/></svg>' +
            '</button>'
          );
        }).join('') : '<div class="card" style="text-align:center;color:var(--muted);padding:20px;">当前筛选下暂无推荐动作，可切换部位、器械或展开全量动作库</div>';

        // Once a part or equipment chip is tapped, the rest of the library under that filter follows the
        // recommendations directly, so there is no need to open the full library to see it.
        let libHtml = '';
        if (ov.browsed) {
          const part = recPart, equip = ov.equipFilter || '';
          const skip = new Set(recs.map(r => r.ex.k).concat(repExclude, repSource ? [repSource.k] : []));
          const rest = LIST.concat(customList).filter(ex => !skip.has(ex.k) && allowed(ex) &&
            (part === '全部' || ex.p === part) &&
            (!equip || (equip === 'other' ? !repSource || ex.e !== repSource.e : ex.e === equip)));
          const shown = rest.slice(0, ov.libShown || PAGE_SIZE);
          const label = [part === '全部' ? '全部部位' : part, equip === 'other' ? '换器械' : equip || '全部器械'].join(' · ');
          libHtml =
            '<div class="replace-sec-head"><span>动作库 · ' + esc(label) + '</span><span class="tabular">' + rest.length + ' 个</span></div>' +
            (shown.length ? shown.map(ex =>
              '<button type="button" class="replace-item" data-act="chooseEx" data-key="' + esc(ex.k) + '">' +
                '<div class="replace-item-main">' +
                  gifHtml(ex.k, 'gif-md') +
                  '<div class="replace-item-info">' +
                    '<div class="replace-item-top"><span class="replace-item-name">' + esc(ex.n) + '</span></div>' +
                    muscleLabels(ex) +
                    '<div class="replace-item-reason tabular">' + esc(ex.p + ' · ' + ex.e) + '</div>' +
                  '</div>' +
                '</div>' +
                '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="var(--dim)" stroke-width="2.2"><path d="M9 6l6 6-6 6"/></svg>' +
              '</button>').join('')
              : '<div class="card" style="text-align:center;color:var(--muted);padding:20px;">这个部位和器械下没有其他动作</div>') +
            (rest.length > shown.length ? '<button type="button" class="btn btn-wide replace-expand-btn" data-act="pickMoreLib">再显示 ' + Math.min(PAGE_SIZE, rest.length - shown.length) + ' 个</button>' : '');
        }

        bodyHtml =
          '<div class="replace-pane">' +
            '<div class="replace-sec-head"><span>' + (recPart === srcPart ? '为你推荐 · 同主练肌群优先' : esc(recPart === '全部' ? '全部部位' : recPart) + ' · 按肌群相近排序') + '</span><span class="tabular">' + recs.length + ' 个</span></div>' +
            itemsHtml +
            libHtml +
            '<button type="button" class="btn btn-wide replace-expand-btn" data-act="pickToggleAll" data-all="1">' + (ov.browsed ? '按部位分组浏览完整动作库 ▾' : '展开动作库 ▾') + '</button>' +
          '</div>';
      } else {
        const rails = PARTS.map(p =>
          '<button type="button" class="rail-btn ' + (ov.part === p ? 'active' : '') + '" data-act="pickPart" data-part="' + p + '">' + p + '</button>'
        ).join('');
        bodyHtml =
          '<div class="lib-split">' +
            '<aside class="muscle-rail">' + rails + '</aside>' +
            '<div id="pick-right" class="lib-right">' + buildGroupedListHtml(ov.part, ov.query, ov.limit, 'chooseEx') + '</div>' +
            equipIndexHtml('pick-right', ov.part, ov.query) +
          '</div>';
      }

      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet" style="height:84%;padding:12px 0 0;background:var(--bg);">' +
          '<div style="padding:0 16px 10px;border-bottom:1px solid var(--border);display:flex;flex-direction:column;gap:10px;">' +
            '<div class="sheet-head">' +
              '<div style="display:flex;align-items:center;gap:8px;min-width:0;">' +
                (isRep && repMove && ov.showAll ? '<button type="button" class="btn btn-sm" data-act="pickToggleAll" data-all="0">‹ 推荐</button>' : '') +
                '<h3 class="sheet-title" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">' + (isRep && repMove ? '替换「' + esc(repMove.name) + '」' : '添加动作') + '</h3>' +
              '</div>' +
              '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button>' +
            '</div>' +
            GYMS.selector(ui.model.personal, esc) +
            '<div class="search-wrap"><svg class="search-icon" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>' +
              '<input id="pick-search" class="search-input" type="search" placeholder="搜索动作、肌群或器械…" value="' + esc(ov.query) + '"></div>' +
            chipsHtml +
          '</div>' +
          bodyHtml +
        '</div>';
      const pi = document.getElementById('pick-search');
      if (pi) {
        pi.addEventListener('input', e => {
          const hadQuery = !!(ov.query || '').trim();
          ov.query = e.target.value;
          ov.limit = PAGE_SIZE;
          const hasQuery = !!ov.query.trim();
          if (isRep && repMove && !ov.showAll && hadQuery !== hasQuery) {
            renderOverlay();
            const nextInput = document.getElementById('pick-search');
            if (nextInput) { nextInput.focus(); nextInput.setSelectionRange(nextInput.value.length, nextInput.value.length); }
          } else if (document.getElementById('pick-right')) {
            fillGrouped('pick-right', true);
          }
        });
      }
      return;
    }

    if (ov.type === 'restSetting') {
      const cur = ov.forDraft ? ui.draft.restSeconds : ui.model.workout.restSeconds;
      const own = ov.custom || !REST_CHOICES.includes(cur);
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head"><h3 class="sheet-title">组间休息时长</h3><button type="button" class="icon-btn" data-act="closeOverlay">✕</button></div>' +
          '<div class="rest-grid">' +
            REST_CHOICES.map(s => '<button type="button" class="btn tabular ' + (!own && cur === s ? 'btn-amber' : '') + '" data-act="setRestVal" data-val="' + s + '">' + (s === 0 ? '关闭' : s + ' 秒') + '</button>').join('') +
            '<button type="button" class="btn ' + (own ? 'btn-amber' : '') + '" data-act="restCustom">' + (own && !ov.custom ? cur + ' 秒' : '自定义') + '</button>' +
          '</div>' +
          (ov.custom ? '<div class="field-row rest-custom"><input id="rest-custom" type="number" inputmode="numeric" min="1" max="900" step="5" value="' +
            (cur > 0 ? cur : 180) + '"><span>秒</span><button type="button" class="btn btn-primary" data-act="setRestCustom">确定</button></div>' +
            '<p class="profile-note">可设 1–900 秒。</p>' : '') +
        '</div>';
      if (ov.custom) { const input = document.getElementById('rest-custom'); if (input) { input.focus(); input.select(); } }
      return;
    }

    if (ov.type === 'pastePlan') {
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet"><div class="sheet-handle"></div>' +
        '<div class="sheet-head"><h3 class="sheet-title">导入训练计划</h3>' +
        '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button></div>' +
        '<div class="sheet-body"><p class="profile-note">从来硬的复制计划，在下方长按粘贴完整文字，包括最后一行计划码。</p>' +
        '<textarea id="plan-text" class="note-input" rows="4" maxlength="70000" aria-label="计划文字" placeholder="粘贴计划文字"></textarea></div>' +
        '<button type="button" class="btn btn-primary btn-wide" data-act="previewPlan">预览计划</button></div>';
      return;
    }

    if (ov.type === 'importPlan') {
      const plan = ov.plan;
      if (!plan) {
        overlayEl.innerHTML =
          '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
          '<div class="sheet"><div class="sheet-handle"></div><h3 class="sheet-title">无法导入</h3>' +
            '<p class="page-sub">' + esc(ov.error) + '</p>' +
            '<button type="button" class="btn btn-ghost btn-wide" data-act="closeOverlay">知道了</button></div>';
        return;
      }
      const shared = Object.create(null);
      for (const c of plan.custom) shared[c.k] = c;
      const name = SHARE.freeName(plan.name, (ui.model.templates || []).map(t => t.name));
      const total = plan.moves.reduce((n, m) => n + m.sets.length, 0);
      const rows = plan.moves.map(m => {
        const known = resolveEx(m.key), own = !known && shared[m.key];
        const work = m.sets.filter(s => s[4] !== 'warmup'), first = (work[0] || m.sets[0]);
        return '<div class="lib-item"><div class="lib-item-main">' + gifHtml(m.key, 'gif-md') +
          '<div style="min-width:0;flex:1;"><div class="lib-item-name">' + esc(m.name) + '</div>' +
          muscleLabels(known) +
          '<div class="lib-item-sub tabular">' + m.sets.length + ' 组 · ' + esc(formatSetBrief(moveMeta(m), first[1], first[2], first[5] || 0)) +
          (own ? ' · <b class="custom-badge">新的自定义动作</b>' : known ? '' : ' · 动作库没有，按名称记录') + '</div></div></div></div>';
      }).join('');
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head"><div><div class="page-sub">收到一个训练计划</div><h3 class="sheet-title">' + esc(plan.name) + '</h3>' +
            '<div class="page-sub tabular">' + plan.moves.length + ' 个动作 · 共 ' + total + ' 组 · 休息 ' + (plan.restSeconds ? plan.restSeconds + 's' : '关闭') +
              (planVolume(plan) ? ' · 计划容量 ' + volText(planVolume(plan)) : '') + '</div></div>' +
            '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button></div>' +
          '<div class="sheet-body">' + rows + '</div>' +
          (name !== plan.name ? '<p class="profile-note">你已有同名计划，这个会保存为「' + esc(name) + '」。</p>' : '') +
          '<button type="button" class="btn btn-primary btn-wide" data-act="importPlan">导入到我的计划</button>' +
          '<button type="button" class="btn btn-ghost btn-wide" data-act="closeOverlay">不导入</button>' +
        '</div>';
      return;
    }

    if (ov.type === 'finish') {
      const w = ui.model.workout;
      const c = calcCounts(w);
      // Workouts adjusted for the week or today's time must not rewrite their plan.
      const changed = hasTemplateChanged(w) && !(T.planLocked && T.planLocked(w));
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div style="text-align:center;padding:4px 0;">' +
            '<div style="font-size:12px;font-weight:800;color:var(--accent);">' + (ui.model.personal?.banter && c.done < c.total ? '这就不行了？' : '训练总结') + '</div>' +
            '<h3 class="sheet-title" style="margin-top:4px;">结束「' + esc(w.name) + '」？</h3>' +
            '<div class="page-sub tabular" style="margin-top:4px;">已完成 ' + c.done + '/' + c.total + ' 组 · ' + trainingMetric([w]).value + ' · 用时 ' + formatDur(T.elapsed(w)) + '</div>' +
          '</div>' +
          (changed ? '<button type="button" class="btn btn-primary btn-wide" style="padding:13px;" data-act="doFinish" data-upd="1">保存记录并同步更新模板</button>' : '') +
          '<button type="button" class="btn ' + (changed ? '' : 'btn-primary') + ' btn-wide" style="padding:13px;" data-act="doFinish" data-upd="0">保存本次训练记录</button>' +
          '<button type="button" class="btn btn-ghost btn-wide" data-act="closeOverlay">继续训练</button>' +
          '<button type="button" class="btn btn-ghost btn-wide btn-discard" data-act="openDiscard">放弃本次训练（不保存）</button>' +
        '</div>';
      return;
    }

    if (ov.type === 'watchFinished') {
      const w = (ui.model.history || []).find(r => r.session === ov.session);
      if (!w) { ui.overlay = null; renderOverlay(); return; }
      const c = calcCounts(w);
      // Workouts adjusted for the week or today's time must not rewrite their plan.
      const changed = hasTemplateChanged(w) && !(T.planLocked && T.planLocked(w));
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="watchDone" data-skip="1"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div style="text-align:center;padding:4px 0;">' +
            '<div style="font-size:12px;font-weight:800;color:var(--accent);">手表已结束训练</div>' +
            '<h3 class="sheet-title" style="margin-top:4px;">「' + esc(w.name) + '」已保存</h3>' +
            '<div class="page-sub tabular" style="margin-top:4px;">已完成 ' + c.done + '/' + c.total + ' 组 · ' + trainingMetric([w]).value + ' · 用时 ' + formatDur(T.elapsed(w)) + '</div>' +
          '</div>' +
          (changed ? '<button type="button" class="btn btn-primary btn-wide" style="padding:13px;" data-act="watchDone" data-upd="1">同步更新模板并查看小结</button>' : '') +
          '<button type="button" class="btn ' + (changed ? '' : 'btn-primary') + ' btn-wide" style="padding:13px;" data-act="watchDone" data-upd="0">' + (changed ? '不更新模板，查看小结' : '训练小结与分享图') + '</button>' +
          '<button type="button" class="btn btn-ghost btn-wide" data-act="watchDone" data-skip="1">稍后再看</button>' +
        '</div>';
      return;
    }

    if (ov.type === 'discard') {
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div style="text-align:center;">' +
            '<h3 class="sheet-title">放弃本次训练？</h3>' +
            '<div class="page-sub" style="margin-top:4px;">当前未保存的数据将被清空，不会记入训练记录</div>' +
          '</div>' +
          '<button type="button" class="btn btn-danger btn-wide" style="padding:13px;" data-act="doDiscard">确认放弃</button>' +
          '<button type="button" class="btn btn-ghost btn-wide" data-act="closeOverlay">取消</button>' +
        '</div>';
      return;
    }

    if (ov.type === 'leaveDraft') {
      // Opened by leaving with changes, or by saving an incomplete template.
      const leaving = !ov.problem || ov.saving;
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<h3 class="sheet-title">' + (leaving ? '保存对模板的修改？' : '还不能保存') + '</h3>' +
          '<p class="page-sub">' + esc(ov.problem || '退出后，这次的修改不会保留。') + '</p>' +
          (ov.problem ? '' : '<button type="button" class="btn btn-primary btn-wide" data-act="saveDraft">保存并退出</button>') +
          (leaving ? '<button type="button" class="btn btn-danger btn-wide" data-act="discardDraft">不保存，直接退出</button>' : '') +
          '<button type="button" class="btn btn-ghost btn-wide" data-act="closeOverlay">继续编辑</button>' +
        '</div>';
      return;
    }

    if (ov.type === 'deleteHistory') {
      const rec = ui.model.history.find(h => h.session === ov.session);
      if (!rec) return closeOverlay();
      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<h3 class="sheet-title">删除这条训练记录？</h3>' +
          '<p class="page-sub">「' + esc(rec.name) + '」将从训练记录中移除，删除后无法恢复。</p>' +
          '<button type="button" class="btn btn-danger btn-wide" data-act="confirmDeleteHistory">确认删除</button>' +
          '<button type="button" class="btn btn-ghost btn-wide" data-act="historyDetail" data-session="' + esc(rec.session) + '">取消</button>' +
        '</div>';
      return;
    }

    if (ov.type === 'historyDetail') {
      const rec = (ui.model.history || []).find(h => h.session === ov.session);
      if (!rec) return closeOverlay();
      const c = calcCounts(rec);
      const dk = dateKey(new Date(rec.startedAt || rec.endedAt));
      const durMin = Math.max(1, Math.round(T.elapsed(rec) / 60000)), metric = trainingMetric([rec]);
      const groups = completedGroups(rec);
      const recMarks = rec.marks || {};
      const bodyRows = groups.map(g => {
        const meta = moveMeta(g);
        return (
          '<div class="card" style="padding:12px;">' +
            '<div style="display:flex;align-items:center;gap:10px;">' +
              gifHtml(g.key, 'gif-sm') +
              '<div class="ex-name">' + esc(g.name) + '</div>' +
            '</div>' +
            '<div class="detail-set-grid">' +
              g.sets.map((s, idx) => {
                const mk = recMarks[s[0]] || {};
                return '<div class="detail-set-pill tabular">#' + (idx + 1) + ' ' + esc(formatSetBrief(meta, s[1], s[2], mk.d || 0, mk.side || '')) + '</div>';
              }).join('') +
            '</div>' +
          '</div>'
        );
      }).join('') || '<div class="card" style="text-align:center;color:var(--muted);">本次无已完成组</div>';

      overlayEl.innerHTML =
        '<div class="overlay-backdrop" data-act="closeOverlay"></div>' +
        '<div class="sheet">' +
          '<div class="sheet-handle"></div>' +
          '<div class="sheet-head">' +
            '<div><div class="page-sub tabular">' + esc(dk) + ' · ' + durMin + ' 分钟</div><h3 class="sheet-title">' + esc(rec.name) + '</h3></div>' +
            '<button type="button" class="icon-btn" data-act="closeOverlay">✕</button>' +
          '</div>' +
          '<div class="cal-stats">' +
            '<div><div class="cal-stat-label">总' + metric.label + '</div><div class="cal-stat-val lime tabular">' + metric.value + '</div></div>' +
            '<div><div class="cal-stat-label">完成组</div><div class="cal-stat-val tabular">' + c.done + '/' + c.total + '</div></div>' +
            '<div><div class="cal-stat-label">动作数</div><div class="cal-stat-val tabular">' + groups.length + ' 个</div></div>' +
          '</div>' +
          '<div class="sheet-body">' + T.html('record',rec) + bodyRows + '</div>' +
          '<button type="button" class="btn btn-primary btn-wide" data-act="insSummary" data-session="' + esc(rec.session) + '">训练小结与分享图</button>' +
          '<button type="button" class="btn btn-danger btn-wide" data-act="deleteHistory" data-session="' + esc(rec.session) + '">删除训练记录</button>' +
        '</div>';
    }
  }

  function profileBack() {
    if (PHOTOS) PHOTOS.close();
    const restore = ui.profilePage === 'measurements' && ui.measureReturn;
    ui.profilePage = ui.profilePage === 'diagnostics' ? 'about' : null;
    render();
    if (restore) {
      const root = bodyEl.querySelector('.profile-root');
      root.scrollTop = restore.scroll;
      for (const [key, value] of restore.dirty) {
        const input = root.querySelector(key === 'name' ? '#profile-name' : '[data-metric="' + key + '"]');
        if (input) input.value = value;
      }
      ui.measureReturn = null;
    }
  }

  function metricValues(form) {
    const values = {};
    form.querySelectorAll('[data-metric]').forEach(input => { values[input.dataset.metric] = Number(input.value); });
    return values;
  }

  function showSheetError(message) {
    const sheet = overlayEl.querySelector('.sheet') || overlayEl.firstElementChild;
    if (!sheet) return;
    let error = sheet.querySelector('[data-sheet-error]');
    if (!error) {
      error = document.createElement('p');
      error.dataset.sheetError = 'true';
      error.className = 'form-error';
      error.setAttribute('role', 'alert');
      sheet.prepend(error);
    }
    error.textContent = message;
    error.scrollIntoView({block:'nearest'});
  }

  function closeOverlay() {
    ui.overlay = null;
    if (ui.pendingShare && ui.mode !== 'editor') { ui.overlay = ui.pendingShare; ui.pendingShare = null; }
    renderOverlay();
  }

  /** A plan copied in another app. Shown now, or once the open sheet or the plan editor closes. */
  window.strengthClipboard = function (text, asked) {
    const plan = SHARE ? SHARE.decode(text) : null;
    if (!plan && !asked) return;
    if(T.rehearsal)T.interruptTutorial();
    const sheet = plan ? { type: 'importPlan', plan } : { type: 'importPlan', error: '剪贴板里的计划不完整。请让对方重新复制整段文字，或检查是否漏了最后一行。' };
    if (!asked && (ui.overlay || ui.mode === 'editor')) { ui.pendingShare = sheet; return; }
    ui.overlay = sheet;
    renderOverlay();
  };

  // ==================== EVENT DELEGATION ====================
  // ---- Long-press drag to reorder: the plan list, and exercises in the plan editor ----
  const drag = { timer: 0, pending: null, state: null, until: 0 };

  function dragDrop(list, from, to) {
    if (list === 'tpl') {
      const plans = ui.model.templates.slice();
      plans.splice(to, 0, plans.splice(from, 1)[0]);
      ui.model.templates = plans;
      render();
      bridgeSend('orderTemplates', { ids: plans.map(t => t.id) });
    } else if (list === 'draft' && ui.draft) {
      ui.draft.moves.splice(to, 0, ui.draft.moves.splice(from, 1)[0]);
      render();
    }
  }

  function dragCancel() {
    clearTimeout(drag.timer);
    drag.timer = 0;
    drag.pending = null;
  }

  function dragStart() {
    const p = drag.pending;
    drag.timer = 0;
    drag.pending = null;
    if (!p || !p.item.isConnected) return;
    const item = p.item, list = item.parentElement, pane = item.closest('.scroll-pane');
    const before = item.getBoundingClientRect().top;
    list.classList.add('dragging-list'); // cards fold to their headers while dragging
    if (pane) pane.scrollTop += item.getBoundingClientRect().top - before; // keep the card under the finger
    const items = Array.from(list.children).filter(e => e.classList.contains('drag-item'));
    const scroll = pane ? pane.scrollTop : 0;
    const rects = items.map(e => { const r = e.getBoundingClientRect(); return { top: r.top + scroll, h: r.height }; });
    const from = items.indexOf(item);
    const gap = items.length > 1 ? Math.max(0, rects[1].top - rects[0].top - rects[0].h) : 0;
    drag.state = { item, items, list, pane, rects, from, to: from, gap, startY: p.y + scroll, y: p.y, frame: 0 };
    item.classList.add('drag-lift');
    try { item.setPointerCapture(p.pointerId); } catch (e) { /* the pointer may already be gone */ }
    if (navigator.vibrate) navigator.vibrate(12);
    dragTick();
  }

  function dragLayout() {
    const st = drag.state;
    const scroll = st.pane ? st.pane.scrollTop : 0;
    const dy = st.y + scroll - st.startY;
    st.item.style.transform = 'translateY(' + dy + 'px)';
    const center = st.rects[st.from].top + st.rects[st.from].h / 2 + dy;
    let to = st.from;
    for (let i = 0; i < st.from; i++) if (center < st.rects[i].top + st.rects[i].h / 2) { to = i; break; }
    for (let i = st.rects.length - 1; i > st.from; i--) if (center > st.rects[i].top + st.rects[i].h / 2) { to = i; break; }
    const size = st.rects[st.from].h + st.gap;
    st.items.forEach((e, i) => {
      if (i === st.from) return;
      const shift = st.from < to && i > st.from && i <= to ? -size : to < st.from && i >= to && i < st.from ? size : 0;
      e.style.transform = shift ? 'translateY(' + shift + 'px)' : '';
    });
    st.to = to;
  }

  function dragTick() {
    const st = drag.state;
    if (!st) return;
    if (st.pane) {
      const box = st.pane.getBoundingClientRect(), edge = 64;
      const speed = st.y < box.top + edge ? -Math.ceil((box.top + edge - st.y) / 6)
        : st.y > box.bottom - edge ? Math.ceil((st.y - box.bottom + edge) / 6) : 0;
      if (speed) st.pane.scrollTop += speed;
    }
    dragLayout();
    st.frame = requestAnimationFrame(dragTick);
  }

  function dragEnd(commit) {
    const st = drag.state;
    if (!st) return;
    cancelAnimationFrame(st.frame);
    dragLayout();
    drag.state = null;
    drag.until = Date.now() + 450; // the click that follows the drop is not a tap
    st.items.forEach(e => { e.style.transform = ''; });
    st.item.classList.remove('drag-lift');
    st.list.classList.remove('dragging-list');
    if (commit && st.to !== st.from) dragDrop(st.list.dataset.list, st.from, st.to);
  }

  bodyEl.addEventListener('pointerdown', ev => {
    if (ev.button > 0 || drag.state) return;
    const handle = ev.target.closest('[data-drag-handle]');
    if (!handle || ev.target.closest('button, input, textarea, select')) return;
    const item = handle.closest('.drag-item');
    if (!item || !item.parentElement || !item.parentElement.classList.contains('drag-list')) return;
    if (item.parentElement.querySelectorAll(':scope > .drag-item').length < 2) return;
    dragCancel();
    drag.pending = { item, pointerId: ev.pointerId, x: ev.clientX, y: ev.clientY };
    drag.timer = setTimeout(dragStart, 380);
  });
  document.addEventListener('pointermove', ev => {
    if (drag.state) { drag.state.y = ev.clientY; dragLayout(); return; }
    const p = drag.pending;
    if (p && Math.hypot(ev.clientX - p.x, ev.clientY - p.y) > 8) dragCancel(); // a scroll, not a long press
  });
  document.addEventListener('pointerup', () => { if (drag.state) dragEnd(true); else dragCancel(); });
  document.addEventListener('pointercancel', () => { if (drag.state) dragEnd(false); else dragCancel(); });
  // While dragging the page must not scroll under the finger.
  document.addEventListener('touchmove', ev => { if (drag.state) ev.preventDefault(); }, { passive: false });
  document.addEventListener('contextmenu', ev => { if (drag.pending || drag.state) ev.preventDefault(); });

  document.addEventListener('click', function (ev) {
    if (Date.now() < drag.until) { ev.preventDefault(); ev.stopPropagation(); return; }
    const tabBtn = ev.target.closest('.tab-btn');
    if (tabBtn && tabBtn.dataset.tab) {
      if (tabBtn.dataset.tab === 'analysis' && !ui.analysisMode) ui.analysisMode = 'muscles';
      ui.measureReturn = null;
      // 记录 opens on the calendar; its segments switch to the analysis views (ui.tab 'analysis').
      ui.tab = tabBtn.dataset.tab;
      ui.profilePage = null;
      if (INS) INS.reset();
      if (PHOTOS) PHOTOS.close();
      ui.mode = 'tabs';
      ui.overlay = null;
      render();
      return;
    }

    const btn = ev.target.closest('[data-act]');
    if (!btn) return;
    const act = btn.dataset.act;
    // Menu items in a tool sheet close it before acting.
    if (btn.dataset.close && btn.closest('.tool-panel')) T.close();

    if (act === 'openCreate') { openCreateMenu(); return; }

    if (act === 'openMeasurements') {
      const root = btn.closest('.profile-root');
      // Restore only unsaved fields. Other fields should reflect edits made in the log.
      ui.measureReturn = { scroll:root.scrollTop, dirty:[...root.querySelectorAll('form input')]
        .filter(input => input.value !== input.defaultValue).map(input => [input.dataset.metric || 'name', input.value]) };
      ui.profilePage = 'measurements';
      ui.allMeasurements = false;
      render();
      return;
    }
    if (act === 'openReview') { ui.overlay = { type:'review' }; renderOverlay(); return; }
    if (act === 'openGyms') {
      ui.overlay = { type:'gyms', back: ui.overlay?.type === 'picker' ? ui.overlay : null };
      renderOverlay();
      return;
    }
    if (act === 'closeOverlay') { closeOverlay(); return; }
    if (INS && act.startsWith('ins')) { INS.handle(act, btn); return; }
    if (PHOTOS && act.startsWith('photo')) { PHOTOS.handle(act, btn); return; }
    if (act === 'openPhotos') {
      ui.profilePage = 'photos';
      render();
      const pane = bodyEl.querySelector('.scroll-pane');
      if (pane) pane.scrollTop = 0;
      return;
    }
    if (act === 'setBodySex') {
      ui.model.personal = Object.assign({}, ui.model.personal, { bodySex: btn.dataset.sex });
      bridgeSend('setBodySex', { sex: btn.dataset.sex });
      render();
      return;
    }
    if (act === 'resumeActive') { ui.mode = 'active'; ui.overlay = null; render(); return; }
    if (act === 'minimizeActive') { ui.mode = 'tabs'; ui.tab = 'train'; render(); return; }
    if (act === 'bridge' && btn.dataset.cmd === 'readClipboard' && ui.model.app?.manualPlan) {
      ui.overlay = { type: 'pastePlan' };
      renderOverlay();
      return;
    }
    if (act === 'previewPlan') {
      window.strengthClipboard(document.getElementById('plan-text').value, true);
      return;
    }
    if (act === 'bridge') { bridgeSend(btn.dataset.cmd); return; }
    if (act === 'openAbout' || act === 'openDiagnostics' || act === 'openCloudPage') {
      ui.profilePage = act === 'openAbout' ? 'about' : act === 'openCloudPage' ? 'cloud' : 'diagnostics';
      render();
      bodyEl.querySelector('.scroll-pane').scrollTop = 0;
      return;
    }
    if (act === 'profileBack') { profileBack(); return; }
    if (act === 'liveUpdateSettings') { bridgeSend('liveUpdateSettings'); return; }
    if (act === 'toggleMeasurements') { ui.allMeasurements = !ui.allMeasurements; render(); return; }
    if (act === 'gptUndo') {
      if (ui.gptUndoArm === btn.dataset.id) {
        ui.gptUndoArm = null;
        bridgeSend('gptUndo', { id: btn.dataset.id });
      } else ui.gptUndoArm = btn.dataset.id;
      const card = document.getElementById('cloud-sync-card');
      if (card) card.outerHTML = cloudSyncCard();
      return;
    }
    if (act === 'gptAll') {
      ui.gptAll = !ui.gptAll;
      const card = document.getElementById('cloud-sync-card');
      if (card) card.outerHTML = cloudSyncCard();
      return;
    }
    if (act === 'openCloudSync') { ui.overlay = { type: 'cloudSync' }; renderOverlay(); return; }
    if (act === 'syncEnabled') {
      const form = btn.closest('form');
      form.elements.enabled.value = btn.dataset.on;
      form.querySelectorAll('[data-act="syncEnabled"]').forEach(b => {
        const sel = b === btn;
        b.classList.toggle('on', sel);
        b.setAttribute('aria-pressed', String(sel));
      });
      return;
    }
    if (act === 'cloudSyncClear') { bridgeSend('cloudSyncClear'); closeOverlay(); return; }
    if (act === 'toggleBanter') {
      bridgeSend('saveBanter', { enabled: !ui.model.personal?.banter });
      return;
    }
    if (act === 'openThemes') {
      ui.overlay = { type: 'themes' };
      renderOverlay();
      return;
    }
    if (act === 'chooseTheme' && THEMES) {
      const id = THEMES.apply(btn.dataset.theme);
      ui.model.personal = Object.assign({}, ui.model.personal, { theme: id });
      bridgeSend('saveTheme', { theme: id });
      render();
      return;
    }
    if (act === 'openBodyFields') {
      ui.overlay = { type: 'bodyFields', fields: (ui.model.personal.fields || []).slice() };
      renderOverlay();
      return;
    }
    if (act === 'toggleBodyField') {
      const key = btn.dataset.key;
      const fields = ui.overlay.fields;
      ui.overlay.fields = fields.includes(key) ? fields.filter(k => k !== key) : fields.concat(key);
      renderOverlay();
      return;
    }
    if (act === 'saveBodyFields') {
      bridgeSend('saveBodyFields', { fields: ui.overlay.fields });
      closeOverlay();
      return;
    }
    if (act === 'editMeasurement') {
      ui.overlay = { type: 'editMeasurement', day: btn.dataset.day };
      renderOverlay();
      return;
    }
    if (act === 'deleteMeasurement') {
      if (btn.dataset.armed !== '1') {
        btn.dataset.armed = '1';
        btn.textContent = '再点一次确认删除';
        return;
      }
      bridgeSend('deleteMeasurement', { day: ui.overlay.day });
      closeOverlay();
      return;
    }
    if (act === 'bodyMetric') {
      if (Object.hasOwn(BODY_METRICS, btn.dataset.key)) {
        ui.bodyMetric = btn.dataset.key;
        for (const option of btn.parentElement.querySelectorAll('button')) {
          option.classList.toggle('btn-primary', option === btn);
          option.setAttribute('aria-pressed', String(option === btn));
        }
        document.getElementById('body-trend').innerHTML = T.html('trendContent', measurements());
      }
      return;
    }

    if (act === 'shareTpl') {
      const tpl = ui.model.templates.find(t => t.id === Number(btn.dataset.id));
      if (!tpl || !SHARE) return;
      const own = key => {
        const c = CUSTOM[key];
        if (!c) return null;
        const out = { k: key, n: c.n, p: c.p, e: c.e };
        if (c.lt) out.lt = c.lt;
        if (c.sd) out.sd = c.sd;
        if (c.ld) out.ld = c.ld;
        return out;
      };
      bridgeSend('copyText', { text: SHARE.encode(tpl, own) });
      btn.textContent = '已复制，粘贴到微信等发给好友';
      return;
    }
    if (act === 'importPlan' && ui.overlay?.type === 'importPlan' && ui.overlay.plan) {
      const plan = ui.overlay.plan;
      const name = SHARE.freeName(plan.name, (ui.model.templates || []).map(t => t.name));
      const custom = plan.custom.filter(c => !BY_KEY[c.k]);
      if (!ui.model.app?.manualPlan) syncCustom(customList.concat(custom.filter(c => !CUSTOM[c.k])));
      bridgeSend('importPlan', { template: { id: 0, name, restSeconds: plan.restSeconds, moves: plan.moves, ...(plan.cycle ? { cycle: plan.cycle } : {}) }, custom });
      closeOverlay();
      if (ui.mode === 'tabs') { ui.tab = 'train'; ui.profilePage = null; if (INS) INS.reset(); render(); }
      return;
    }
    if (act === 'restCustom') {
      ui.overlay.custom = true;
      renderOverlay();
      return;
    }
    if (act === 'setRestCustom') {
      const value = Math.round(Number(document.getElementById('rest-custom').value));
      if (!(value >= 1 && value <= 900)) return;
      applyRest(value);
      return;
    }
    if (act === 'previewTpl') {
      ui.overlay = { type: 'previewTpl', id: Number(btn.dataset.id) };
      renderOverlay();
      return;
    }
    if (act === 'startTpl') {
      ev.stopPropagation();
      const tpl = ui.model.templates.find(t => t.id === Number(btn.dataset.id));
      if (!tpl) return;
      ui.overlay = null;
      closeOverlay();
      T.start(tpl);
      return;
    }
    if (act === 'startBlank') {
      ui.overlay = null;
      closeOverlay();
      T.start({ id:0,name:'自由力量训练',restSeconds:defaultRest(),moves:[] });
      return;
    }
    if (act === 'newTpl') {
      openDraft({ id: 0, name: '', restSeconds: defaultRest(), moves: [] });
      return;
    }
    if (act === 'editTpl') {
      ev.stopPropagation();
      const tpl = ui.model.templates.find(t => t.id === Number(btn.dataset.id));
      if (!tpl) return;
      openDraft(JSON.parse(JSON.stringify(tpl)));
      return;
    }
    if (act === 'closeEditor') { requestLeaveEditor(); return; }
    if (act === 'discardDraft') { leaveEditor(); return; }
    if (act === 'saveDraft') {
      if (!ui.draft) return;
      const name = (ui.draft.name || '').trim();
      const problem = !name ? '请先填写模板名称' : !ui.draft.moves.length ? '请至少添加一个动作' : '';
      if (problem) {
        ui.overlay = { type: 'leaveDraft', problem, saving: ui.overlay && ui.overlay.type === 'leaveDraft' };
        renderOverlay();
        return;
      }
      bridgeSend('saveTemplate', { template: Object.assign({}, ui.draft, { name }) });
      leaveEditor();
      return;
    }
    if (act === 'deleteDraft') {
      if (ui.draft && ui.draft.id) bridgeSend('deleteTemplate', { id: ui.draft.id });
      leaveEditor();
      return;
    }
    if (act === 'draftAddSet') {
      const g = ui.draft.moves[Number(btn.dataset.gi)];
      if (g && g.sets.length < 30) {
        const last = g.sets[g.sets.length - 1] || [0, 200, 10, 0];
        const dist = last[5] || 0;
        if (last[6]) {
          if (g.sets.length > 28) return;
          for (const side of ['L', 'R']) {
            const ref = g.sets.slice().reverse().find(row => row[6] === side) || last;
            g.sets.push([0, ref[1], ref[2], 0, '', ref[5] || 0, side]);
          }
        } else g.sets.push(dist > 0 ? [0, last[1], last[2], 0, '', dist] : [0, last[1], last[2], 0]);
        render();
      }
      return;
    }
    if (act === 'draftAddWarmup') {
      const g = ui.draft.moves[Number(btn.dataset.gi)];
      if (g && g.sets.length < 30) {
        let at = 0;
        while (at < g.sets.length && g.sets[at][4] === 'warmup') at++;
        const ref = at < g.sets.length ? g.sets[at] : g.sets[at - 1];
        const weight = at < g.sets.length ? Math.round(ref[1] / 2 / 25) * 25 : ref[1];
        const meta = moveMeta(g);
        const col2 = isTimedLog(meta.log) ? ref[2] : (meta.log === 'weight_distance' ? 0 : 10);
        const dist = ref[5] || 0;
        g.sets.splice(at, 0, dist > 0 ? [0, weight, col2, 0, 'warmup', dist] : [0, weight, col2, 0, 'warmup']);
        render();
      }
      return;
    }
    if (act === 'draftRemoveSet') {
      const g = ui.draft.moves[Number(btn.dataset.gi)];
      if (g && g.sets.length > 1) { g.sets.splice(Number(btn.dataset.si), 1); render(); }
      return;
    }
    if (act === 'draftRemoveMove') {
      ui.draft.moves.splice(Number(btn.dataset.gi), 1);
      render();
      return;
    }
    if (act === 'openDraftRest') { ui.overlay = { type: 'restSetting', forDraft: true }; renderOverlay(); return; }

    // Active workout mutations
    if (act === 'toggleFold') {
      const w = ui.model.workout;
      const gi = Number(btn.dataset.gi), g = w && w.moves[gi];
      if (!g) return;
      const fold = foldFor(w), k = foldKey(g, gi);
      if (isFolded(w, g, gi)) { fold.open[k] = true; delete fold.closed[k]; }
      else { fold.closed[k] = true; delete fold.open[k]; }
      saveFold();
      renderActiveWorkout();
      return;
    }
    if (act === 'focusSet') {
      const w = ui.model.workout;
      if (w) bridgeSend('select', { session: w.session, id: Number(btn.dataset.id) });
      return;
    }
    if (act === 'toggleDone') {
      const w = ui.model.workout;
      const rowId = Number(btn.dataset.id);
      const prev = Number(btn.dataset.prev);
      const next = prev === 1 ? 0 : 1;
      const entry = findRowById(w, rowId);
      if (entry) {
        // Finishing the last set folds the card again; reopening a set shows it.
        const fold = foldFor(w), k = foldKey(entry.group, entry.gi);
        delete fold.open[k];
        delete fold.closed[k];
        saveFold();
      }
      bridgeSend('edit', { session: w.session, id: rowId, op: 'done', expected: prev, value: next, token: 0 });
      return;
    }
    if (act === 'addWarmup') {
      bridgeSend('addWarmup', { session: ui.model.workout.session, index: Number(btn.dataset.gi) });
      return;
    }
    if (act === 'addSet') {
      bridgeSend('addSet', { session: ui.model.workout.session, index: Number(btn.dataset.gi) });
      return;
    }
    if (act === 'removeSet') {
      bridgeSend('removeSet', { session: ui.model.workout.session, index: Number(btn.dataset.gi), row: Number(btn.dataset.si) });
      return;
    }
    if (act === 'removeMove') {
      bridgeSend('removeMove', { session: ui.model.workout.session, index: Number(btn.dataset.gi) });
      return;
    }
    if (act === 'restDelta') {
      const w = ui.model.workout;
      bridgeSend('edit', { session: w.session, id: 0, op: 'rest', expected: 0, value: Number(btn.dataset.val), token: w.restToken || 0 });
      return;
    }
    if (act === 'openRestSetting') { ui.overlay = { type: 'restSetting', forDraft: false }; renderOverlay(); return; }
    if (act === 'setRestVal') { applyRest(Number(btn.dataset.val)); return; }
    if (act === 'openFinish') { ui.overlay = { type: 'finish' }; renderOverlay(); return; }
    if (act === 'doFinish') {
      const finished = ui.model.workout.session;
      bridgeSend('finish', { session: finished, update: btn.dataset.upd === '1' });
      ui.overlay = null;
      ui.mode = 'tabs';
      ui.tab = 'history';
      const now = new Date();
      ui.calYear = now.getFullYear();
      ui.calMonth = now.getMonth() + 1;
      ui.selDate = dateKey(now);
      if (INS) { INS.reset(); INS.open({ page: 'summary', session: finished, pendingSince: Date.now() }); return; }
      render();
      return;
    }
    if (act === 'watchDone') {
      const session = ui.overlay && ui.overlay.session;
      ui.overlay = null;
      if (!session) { render(); return; }
      ui.watchSeen = session;
      if (btn.dataset.upd === '1') bridgeSend('updatePlanFrom', { session: session });
      bridgeSend('watchFinishedSeen', { session: session });
      if (btn.dataset.skip !== '1' && INS) { INS.reset(); INS.open({ page: 'summary', session: session }); return; }
      render();
      return;
    }
    if (act === 'openDiscard') { ui.overlay = { type: 'discard' }; renderOverlay(); return; }
    if (act === 'doDiscard') {
      bridgeSend('discard', { session: ui.model.workout.session });
      ui.overlay = null;
      ui.mode = 'tabs';
      ui.tab = 'train';
      render();
      return;
    }

    if (act === 'timerOpen') {
      const rowId = Number(btn.dataset.id);
      const entry = findRowById(ui.model.workout, rowId);
      if (!entry) return;
      if (ui.timer && ui.timer.rowId === rowId) {
        if (ui.timer.running) {
          ui.timer.elapsedMs = timerElapsedMs(ui.timer);
          ui.timer.running = false;
        } else {
          ui.timer = null;
        }
      } else {
        ui.timer = {
          rowId, mode: 'up', running: true, startedAt: Date.now(), elapsedMs: 0,
          targetSec: Math.max(5, entry.row[2] || 60), alerted: false
        };
      }
      renderActiveWorkout();
      return;
    }
    if (act === 'timerMode' && ui.timer) {
      ui.timer.mode = btn.dataset.mode === 'down' ? 'down' : 'up';
      ui.timer.running = false;
      ui.timer.elapsedMs = 0;
      ui.timer.alerted = false;
      renderActiveWorkout();
      return;
    }
    if (act === 'timerToggle' && ui.timer) {
      if (ui.timer.running) {
        ui.timer.elapsedMs = timerElapsedMs(ui.timer);
        ui.timer.running = false;
      } else {
        if (ui.timer.mode === 'down' && timerCurrentSec(ui.timer) === 0) {
          ui.timer.elapsedMs = 0;
          ui.timer.alerted = false;
        }
        ui.timer.startedAt = Date.now();
        ui.timer.running = true;
      }
      renderActiveWorkout();
      return;
    }
    if (act === 'timerReset' && ui.timer) {
      ui.timer.running = false;
      ui.timer.elapsedMs = 0;
      ui.timer.alerted = false;
      renderActiveWorkout();
      return;
    }
    if (act === 'timerDone' && ui.timer) {
      const w = ui.model.workout;
      const entry = findRowById(w, ui.timer.rowId);
      if (entry) {
        const elapsedSec = Math.floor(timerElapsedMs(ui.timer) / 1000);
        const recorded = ui.timer.mode === 'down'
          ? (timerCurrentSec(ui.timer) === 0 ? ui.timer.targetSec : Math.max(1, elapsedSec))
          : Math.max(1, elapsedSec);
        const clamped = Math.min(86400, recorded);
        if (clamped !== entry.row[2]) {
          bridgeSend('edit', { session: w.session, id: entry.row[0], op: 'reps', expected: entry.row[2], value: clamped, token: 0 });
        }
        if (entry.row[3] === 0) {
          const fold = foldFor(w), k = foldKey(entry.group, entry.gi);
          delete fold.open[k];
          delete fold.closed[k];
          saveFold();
          bridgeSend('edit', { session: w.session, id: entry.row[0], op: 'done', expected: 0, value: 1, token: 0 });
        }
      }
      ui.timer = null;
      renderActiveWorkout();
      return;
    }

    if (act === 'openMoveMenu') {
      ui.overlay = { type: 'moveMenu', target: btn.dataset.target || 'active', gi: Number(btn.dataset.gi) };
      renderOverlay();
      return;
    }
    if (act === 'moveSetLoad' && ui.overlay?.type === 'moveMenu') {
      const ov = ui.overlay, load = btn.dataset.val;
      const isDraft = ov.target === 'draft';
      const w = isDraft ? null : ui.model.workout;
      const g = isDraft ? (ui.draft && ui.draft.moves[ov.gi]) : (w && w.moves[ov.gi]);
      if (!g) return;
      const meta = moveMeta(g);
      const prefKey = STATS.storedKey(ui.model.personal?.exercisePrefs, g.key);
      const nextPref = Object.assign({}, exercisePref(g.key), { load });
      if (ui.model.personal) {
        const prefs = Object.assign({}, ui.model.personal.exercisePrefs || {});
        prefs[prefKey] = nextPref;
        ui.model.personal = Object.assign({}, ui.model.personal, { exercisePrefs: prefs });
      }
      bridgeSend('saveExercisePref', { key: prefKey, pref: nextPref });
      if (isDraft) {
        if (load === 'total') delete g.load; else g.load = load;
        render();
      } else {
        const payload = attachMeta({ session: w.session, index: ov.gi }, Object.assign({}, meta, { load }));
        bridgeSend('setMoveMeta', payload);
      }
      renderOverlay();
      return;
    }
    if (act === 'moveSetSplit' && ui.overlay?.type === 'moveMenu') {
      const ov = ui.overlay, enabled = btn.dataset.val === '1';
      const isDraft = ov.target === 'draft';
      const w = isDraft ? null : ui.model.workout;
      const g = isDraft ? (ui.draft && ui.draft.moves[ov.gi]) : (w && w.moves[ov.gi]);
      if (!g) return;
      if (isDraft) {
        const rows = STATS.splitPlanRows(g.sets, enabled);
        if (!rows) { showSheetError('分记后超过 30 组或左右数据不同，请先调整组数和数值。'); return; }
        g.sets = rows;
      } else if (!enabled && !STATS.canMergeSides(g.sets, w.marks || {})) {
        showSheetError('请先完成正在进行的左右组，或将未完成的左右组调整为相同数值。');
        return;
      } else if (enabled && g.sets.length + g.sets.filter(s => !s[3] && !w.marks?.[s[0]]?.side && w.marks?.[s[0]]?.t !== 'warmup').length > 30) {
        showSheetError('左右分记后超过 30 组，请先减少组数。');
        return;
      }
      const prefKey = STATS.storedKey(ui.model.personal?.exercisePrefs, g.key);
      const nextPref = Object.assign({}, exercisePref(g.key), { splitSides: enabled });
      if (!enabled) delete nextPref.splitSides;
      if (ui.model.personal) {
        const prefs = Object.assign({}, ui.model.personal.exercisePrefs || {});
        if (Object.keys(nextPref).length) prefs[prefKey] = nextPref; else delete prefs[prefKey];
        ui.model.personal = Object.assign({}, ui.model.personal, { exercisePrefs: prefs });
      }
      bridgeSend('saveExercisePref', { key: prefKey, pref: Object.keys(nextPref).length ? nextPref : null });
      if (!isDraft) {
        bridgeSend('splitSides', { session: w.session, index: ov.gi, enabled });
      }
      closeOverlay();
      if (isDraft) render();
      return;
    }
    if (act === 'moveSetTimeWeight' && ui.overlay?.type === 'moveMenu') {
      const ov = ui.overlay, on = btn.dataset.val === '1';
      const isDraft = ov.target === 'draft';
      const g = isDraft ? (ui.draft && ui.draft.moves[ov.gi]) : (ui.model.workout && ui.model.workout.moves[ov.gi]);
      if (!g) return;
      if (on) ui.timeWeightOn[g.key] = true; else delete ui.timeWeightOn[g.key];
      closeOverlay();
      render();
      return;
    }
    if (act === 'moveOpenNote') {
      const key = STATS.storedKey(ui.model.personal?.notes, btn.dataset.key);
      const text = (ui.model.personal && ui.model.personal.notes && ui.model.personal.notes[key]) || '';
      ui.overlay = { type: 'note', key, text };
      renderOverlay();
      return;
    }

    // Custom Numeric Keypad
    if (act === 'openPad') {
      const target = btn.dataset.target;
      const field = btn.dataset.field;
      if (target === 'active') {
        const entry = findRowById(ui.model.workout, Number(btn.dataset.id));
        if (!entry) return;
        const meta = moveMeta(entry.group);
        const fields = fieldsForLog(meta.log, hasTimeWeight(entry.group, meta));
        const mark = (ui.model.workout.marks || {})[entry.row[0]] || {};
        const rawVal = field === 'weight' ? entry.row[1] : field === 'distance' ? (mark.d || 0) : entry.row[2];
        const unit = field === 'distance' ? (meta.log === 'weight_distance' || (rawVal > 0 && rawVal < 1000) ? 'm' : 'km') : '';
        const text = field === 'weight' ? kg(rawVal)
          : field === 'time' ? formatSec(rawVal)
          : field === 'distance' ? distInputText(rawVal, unit)
          : String(rawVal);
        ui.overlay = {
          type: 'keypad', target: 'active', rowId: entry.row[0], field, log: meta.log, load: meta.load, sides: meta.sides, side: mark.side || '', fields, unit,
          expected: rawVal, title: entry.group.name + ' · 第 ' + (entry.si + 1) + ' 组' + (mark.side ? ' (' + mark.side + ')' : ''),
          text, fresh: true
        };
      } else {
        const gi = Number(btn.dataset.gi), si = Number(btn.dataset.si);
        const g = ui.draft.moves[gi], s = g.sets[si];
        const meta = moveMeta(g);
        const fields = fieldsForLog(meta.log, hasTimeWeight(g, meta));
        const rawVal = field === 'weight' ? s[1] : field === 'distance' ? (s[5] || 0) : s[2];
        const unit = field === 'distance' ? (meta.log === 'weight_distance' || (rawVal > 0 && rawVal < 1000) ? 'm' : 'km') : '';
        const text = field === 'weight' ? kg(rawVal)
          : field === 'time' ? formatSec(rawVal)
          : field === 'distance' ? distInputText(rawVal, unit)
          : String(rawVal);
        ui.overlay = {
          type: 'keypad', target: 'draft', gi, si, field, log: meta.log, load: meta.load, sides: meta.sides, side: '', fields, unit,
          title: g.name + ' · 第 ' + (si + 1) + ' 组',
          text, fresh: true
        };
      }
      renderOverlay();
      return;
    }
    if (act === 'padUnit' && ui.overlay?.type === 'keypad' && ui.overlay.field === 'distance') {
      const ov = ui.overlay;
      const nextUnit = btn.dataset.unit === 'm' ? 'm' : 'km';
      if (ov.unit !== nextUnit) {
        const meters = parseDistMeters(ov.text, ov.unit);
        ov.unit = nextUnit;
        ov.text = distInputText(meters || 0, nextUnit);
        ov.fresh = true;
        renderOverlay();
      }
      return;
    }
    if (act === 'padKey') {
      const ov = ui.overlay;
      const k = btn.dataset.val;
      if (k === '⌫') { ov.text = ov.fresh ? '' : ov.text.slice(0, -1); ov.fresh = false; }
      else if (k === '.') { if (ov.fresh) { ov.text = '0.'; ov.fresh = false; } else if (!ov.text.includes('.')) ov.text += '.'; }
      else if (k === ':') {
        if (ov.fresh) { ov.text = '0:'; ov.fresh = false; }
        else if ((ov.text.match(/:/g) || []).length < 2) ov.text += ':';
      } else {
        if (ov.fresh) { ov.text = k === '00' ? '0' : k; ov.fresh = false; }
        else {
          const next = ov.text + k;
          if (ov.field === 'weight' && next.includes('.') && next.split('.')[1].length > 1) return;
          if (ov.field === 'distance' && ov.unit === 'km' && next.includes('.') && next.split('.')[1].length > 2) return;
          const maxLen = ov.field === 'time' ? 8 : (ov.field === 'distance' ? 7 : 5);
          if (next.length > maxLen) return;
          ov.text = next;
        }
      }
      renderOverlay();
      return;
    }
    if (act === 'padStep') {
      const ov = ui.overlay;
      const delta = Number(btn.dataset.val);
      if (ov.field === 'time') {
        const cur = parseTimeText(ov.text) || 0;
        const next = Math.max(0, Math.min(86400, cur + delta));
        ov.text = formatSec(next);
      } else if (ov.field === 'distance') {
        const curMeters = parseDistMeters(ov.text, ov.unit) || 0;
        const deltaMeters = ov.unit === 'km' ? Math.round(delta * 1000) : Math.round(delta);
        const next = Math.max(0, Math.min(500000, curMeters + deltaMeters));
        ov.text = distInputText(next, ov.unit);
      } else {
        const cur = parseFloat(ov.text) || 0;
        const max = ov.field === 'weight' ? 500 : 999;
        const next = Math.max(0, Math.min(max, Math.round((cur + delta) * 10) / 10));
        ov.text = ov.field === 'weight' ? (Number.isInteger(next) ? String(next) : next.toFixed(1)) : String(Math.round(next));
      }
      ov.fresh = false;
      renderOverlay();
      return;
    }
    if (act === 'padCommit') { commitKeypad(false); return; }
    if (act === 'padSwitch') { commitKeypad(true); return; }
    if (act === 'padFill') { fillKeypad(Number(btn.dataset.dir)); return; }

    // Library & Picker
    if (act === 'libPart') {
      ui.libPart = btn.dataset.part;
      ui.libLimit = PAGE_SIZE;
      btn.parentElement.querySelectorAll('.rail-btn').forEach(item => item.classList.toggle('active', item === btn));
      fillGrouped('lib-right', true);
      return;
    }
    if (act === 'loadMoreLib') {
      loadMore(ui.overlay && ui.overlay.type === 'picker' ? 'pick-right' : 'lib-right');
      return;
    }
    if (act === 'motionType') {
      demos.switchPreview(btn);
      return;
    }
    if (act === 'exDetail') {
      ui.overlay = { type: 'exDetail', key: btn.dataset.key };
      renderOverlay();
      return;
    }
    if (act === 'addFromDetail') {
      const ex = resolveEx(btn.dataset.key);
      if (!ex) return;
      const meta = defaultMetaFor(ex);
      const defs = defaultValuesFor(ex, meta);
      const splitSides = meta.sides === 'single' && !!exercisePref(ex.k).splitSides;
      if (isActive()) {
        const payload = attachMeta({
          session: ui.model.workout.session, key: ex.k, name: ex.n.slice(0, 60),
          weight: defs.weight, reps: defs.reps, sets: 4
        }, meta);
        if (defs.distance > 0) payload.distance = defs.distance;
        if (splitSides) payload.splitSides = true;
        bridgeSend('addMove', payload);
        ui.overlay = null;
        ui.mode = 'active';
        render();
      } else {
        const mk = () => defs.distance > 0 ? [0, defs.weight, defs.reps, 0, '', defs.distance] : [0, defs.weight, defs.reps, 0];
        const move = attachMeta({ key: ex.k, name: ex.n.slice(0, 60), sets: STATS.splitPlanRows([mk(), mk(), mk(), mk()], splitSides) }, meta);
        ui.overlay = null;
        ui.mode = 'active';
        T.start({ id:0,name:ex.n.slice(0,28),restSeconds:defaultRest(),moves:[move] });
      }
      return;
    }
    if (act === 'openPicker') {
      ui.overlay = { type: 'picker', mode: btn.dataset.mode, gi: Number(btn.dataset.gi || -1), part: '全部', query: '', limit: PAGE_SIZE, equipFilter: '', showAll: false };
      renderOverlay();
      return;
    }
    if (act === 'pickEquip' && ui.overlay?.type === 'picker') {
      ui.overlay.equipFilter = btn.dataset.equip || '';
      ui.overlay.showAll = false;
      ui.overlay.browsed = true;
      ui.overlay.libShown = PAGE_SIZE;
      renderOverlay();
      return;
    }
    if (act === 'pickRecPart' && ui.overlay?.type === 'picker') {
      ui.overlay.recPart = btn.dataset.part === ui.overlay.srcPart ? '' : btn.dataset.part;
      ui.overlay.showAll = false;
      ui.overlay.browsed = true;
      ui.overlay.libShown = PAGE_SIZE;
      renderOverlay();
      return;
    }
    if (act === 'pickMoreLib' && ui.overlay?.type === 'picker') {
      const pane = overlayEl.querySelector('.replace-pane');
      const top = pane ? pane.scrollTop : 0;
      ui.overlay.libShown = (ui.overlay.libShown || PAGE_SIZE) + PAGE_SIZE;
      renderOverlay();
      const next = overlayEl.querySelector('.replace-pane');
      if (next) next.scrollTop = top;
      return;
    }
    if (act === 'pickToggleAll' && ui.overlay?.type === 'picker') {
      ui.overlay.showAll = btn.dataset.all === '1';
      // The full library opens on the part being browsed: the chosen one, else the exercise's own.
      if (ui.overlay.showAll) {
        const want = ui.overlay.recPart || ui.overlay.srcPart;
        if (want && PARTS.includes(want)) { ui.overlay.part = want; ui.overlay.limit = PAGE_SIZE; }
      }
      renderOverlay();
      return;
    }
    if (act === 'pickPart') {
      ui.overlay.part = btn.dataset.part;
      ui.overlay.limit = PAGE_SIZE;
      btn.parentElement.querySelectorAll('.rail-btn').forEach(item => item.classList.toggle('active', item === btn));
      fillGrouped('pick-right', true);
      return;
    }
    if (act === 'chooseEx') {
      const ex = resolveEx(btn.dataset.key);
      if (ui.overlay && ex) chooseExercise(ui.overlay, ex);
      return;
    }
    if (act === 'newCustomEx') {
      const from = ui.overlay && ui.overlay.type === 'picker' ? ui.overlay : null;
      const query = from ? from.query : ui.libQuery;
      const part = (from ? from.part : ui.libPart);
      ui.overlay = { type: 'customEx', name: (query || '').trim().slice(0, 30), part: part === '全部' ? '' : part, equip: '', log: 'weight_reps', back: from, error: '' };
      renderOverlay();
      const input = document.getElementById('custom-name');
      if (input && !input.value) input.focus();
      return;
    }
    if (act === 'customPart' || act === 'customEquip' || act === 'customLog') {
      const ov = ui.overlay;
      ov.name = document.getElementById('custom-name').value;
      if (act === 'customPart') ov.part = btn.dataset.val;
      else if (act === 'customEquip') ov.equip = btn.dataset.val;
      else ov.log = btn.dataset.val;
      ov.error = '';
      renderOverlay();
      return;
    }
    if (act === 'saveCustomEx') { saveCustomExercise(); return; }
    if (act === 'editCustomEx') {
      const own = customList.find(c => c.k === btn.dataset.key);
      if (!own) return;
      ui.overlay = { type: 'customEx', edit: own.k, name: own.n, part: own.p, equip: own.e, log: own.lt || 'weight_reps', detail: ui.overlay, error: '' };
      renderOverlay();
      return;
    }
    if (act === 'mediaToggle') {
      // Like a GIF it just plays; a tap only starts it again if the phone held it back. Test builds can pause it.
      const video = btn.querySelector('video');
      if (!video) return;
      if (video.paused) video.play().catch(err => { btn.classList.add('blocked'); btn.dataset.state = '无法自动播放 · ' + err.name; });
      else if (document.documentElement.classList.contains('debug-media')) video.pause();
      return;
    }
    if (act === 'customMediaOpen') { ui.overlay = { type: 'customMedia', key: btn.dataset.key, back: ui.overlay }; renderOverlay(); return; }
    if (act === 'customMediaBack') { ui.overlay = (ui.overlay && ui.overlay.back) || null; renderOverlay(); return; }
    if (act === 'customMediaSource') {
      bridgeSend(btn.dataset.src, { key: btn.dataset.key });
      ui.overlay = (ui.overlay && ui.overlay.back) || null;
      renderOverlay();
      return;
    }
    if (act === 'customMediaRemove') {
      if (btn.dataset.armed !== '1') { btn.dataset.armed = '1'; btn.textContent = '再点一次确认移除'; return; }
      bridgeSend('customMediaRemove', { key: btn.dataset.key });
      ui.overlay = (ui.overlay && ui.overlay.back) || null;
      renderOverlay();
      return;
    }
    if (act === 'customBack') {
      const back = ui.overlay && (ui.overlay.back || ui.overlay.detail);
      ui.overlay = back || null;
      renderOverlay();
      return;
    }
    if (act === 'deleteCustomEx') {
      if (btn.dataset.armed !== '1') { btn.dataset.armed = '1'; btn.textContent = '再点一次确认删除'; return; }
      const key = btn.dataset.key;
      syncCustom(customList.filter(c => c.k !== key));
      bridgeSend('deleteCustomExercise', { key });
      closeOverlay();
      if (ui.mode === 'tabs' && ui.tab === 'library') fillGrouped('lib-right', false);
      return;
    }
    // Calendar History (tap date ONLY selects date; tap summary card opens detail!)
    if (act === 'calPrev' || act === 'calNext') { shiftMonth(act === 'calNext' ? 1 : -1); return; }
    if (act === 'calDay') {
      ui.selDate = btn.dataset.date;
      renderHistoryTab();
      return;
    }
    if (act === 'historyDetail') {
      ui.overlay = { type: 'historyDetail', session: btn.dataset.session };
      renderOverlay();
      return;
    }
    if (act === 'deleteHistory') {
      ui.overlay = { type: 'deleteHistory', session: btn.dataset.session };
      renderOverlay();
      return;
    }
    if (act === 'confirmDeleteHistory' && ui.overlay?.type === 'deleteHistory') {
      const { session } = ui.overlay;
      closeOverlay();
      bridgeSend('deleteHistory', { session });
    }
  });

  function applyRest(seconds) {
    if (ui.overlay && ui.overlay.forDraft) {
      ui.draft.restSeconds = seconds;
      closeOverlay();
      render();
    } else {
      bridgeSend('setRest', { session: ui.model.workout.session, seconds });
      closeOverlay();
    }
  }

  /** Moves the calendar a month; the grid slides in from the side the finger moved away from. */
  function shiftMonth(dir) {
    ui.calMonth += dir;
    if (ui.calMonth < 1) { ui.calMonth = 12; ui.calYear--; }
    if (ui.calMonth > 12) { ui.calMonth = 1; ui.calYear++; }
    renderHistoryTab();
    const grid = bodyEl.querySelector('.cal-grid');
    if (grid) grid.classList.add(dir > 0 ? 'cal-in-next' : 'cal-in-prev');
  }

  // Swipe the calendar sideways to change month. The card claims horizontal pans (touch-action: pan-y).
  let calSwipe = null;
  document.addEventListener('pointerdown', e => {
    const card = e.target.closest && e.target.closest('.cal-card');
    calSwipe = card && ui.mode === 'tabs' && ui.tab === 'history' ? { x: e.clientX, y: e.clientY, id: e.pointerId } : null;
  });
  document.addEventListener('pointerup', e => {
    if (!calSwipe || e.pointerId !== calSwipe.id) return;
    const dx = e.clientX - calSwipe.x, dy = e.clientY - calSwipe.y;
    calSwipe = null;
    if (Math.abs(dx) < 48 || Math.abs(dx) < Math.abs(dy) * 1.4) return;
    drag.until = Date.now() + 350; // the day under the finger is not tapped
    shiftMonth(dx < 0 ? 1 : -1);
  });
  document.addEventListener('pointercancel', () => { calSwipe = null; });

  /** Adds or swaps in the chosen exercise for the picker `ov` came from. */
  function chooseExercise(ov, ex) {
    const safeName = ex.n.slice(0, 60);
    const meta = defaultMetaFor(ex);
    const defs = defaultValuesFor(ex, meta);
    const isRep = ov.mode === 'replace' || ov.mode === 'draftReplace';
    // When replacing, prefill the replacement exercise's own last-used values rather than carrying over the old exercise's weight.
    const last = isRep ? STATS.lastUsedSet(ui.model.history || [], ex.k) : null;
    const prev = last && last.load === meta.load && last.sides === meta.sides ? last : null;
    const initWeight = prev && prev.log === meta.log ? Math.max(0, Math.min(5000, Math.round((prev.weight || 0) * 10))) : defs.weight;
    const initReps = prev && prev.log === meta.log && prev.reps > 0 ? prev.reps : defs.reps;
    const initDist = prev && prev.log === meta.log && prev.distance > 0 ? prev.distance : defs.distance;
    const splitSides = meta.sides === 'single' && !!exercisePref(ex.k).splitSides;
    if (ov.mode === 'add') {
      const payload = attachMeta({
        session: ui.model.workout.session, key: ex.k, name: safeName,
        weight: defs.weight, reps: defs.reps, sets: 4
      }, meta);
      if (defs.distance > 0) payload.distance = defs.distance;
      if (splitSides) payload.splitSides = true;
      bridgeSend('addMove', payload);
    } else if (ov.mode === 'replace') {
      const payload = attachMeta({
        session: ui.model.workout.session, index: ov.gi, key: ex.k, name: safeName,
        weight: initWeight, reps: initReps
      }, meta);
      if (initDist > 0) payload.distance = initDist;
      if (splitSides) payload.splitSides = true;
      bridgeSend('replace', payload);
    } else if (ov.mode === 'draftAdd') {
      if (ui.draft.moves.length < 24) {
        const mk = () => defs.distance > 0 ? [0, defs.weight, defs.reps, 0, '', defs.distance] : [0, defs.weight, defs.reps, 0];
        ui.draft.moves.push(attachMeta({ key: ex.k, name: safeName, sets: STATS.splitPlanRows([mk(), mk(), mk(), mk()], splitSides) }, meta));
      }
    } else if (ov.mode === 'draftReplace') {
      const old = ui.draft.moves[ov.gi];
      const count = old ? Math.max(1, old.sets.filter(s => s[6] !== 'R').length) : 4;
      const sets = [];
      for (let i = 0; i < count; i++) {
        sets.push(initDist > 0 ? [0, initWeight, initReps, 0, '', initDist] : [0, initWeight, initReps, 0]);
      }
      const rows = STATS.splitPlanRows(sets, splitSides);
      if (!rows) { showSheetError('左右分记后超过 30 组，请先减少组数。'); return; }
      ui.draft.moves[ov.gi] = attachMeta({ key: ex.k, name: safeName, sets: rows }, meta);
    }
    closeOverlay();
    if (ov.mode === 'draftAdd' || ov.mode === 'draftReplace') render();
  }

  /** Saves the custom-exercise form; from a picker the new exercise is chosen straight away. */
  function saveCustomExercise() {
    const ov = ui.overlay;
    const name = document.getElementById('custom-name').value.trim().replace(/\s+/g, ' ');
    ov.name = name;
    // Editing keeps the exercise's key, so its history, notes and demo stay with it.
    const key = ov.edit || SHARE.newCustomKey(new Set(Object.keys(CUSTOM)));
    const same = name && CUSTOM[ov.edit]?.n !== name && LIST.find(ex => SHARE.loose(ex.n) === SHARE.loose(name));
    const twin = name && customList.find(c => c.k !== ov.edit && SHARE.loose(c.n) === SHARE.loose(name));
    ov.error = !name ? '请填写动作名称' : name.length > 30 ? '动作名称最多 30 个字' : !ov.part ? '请选择部位' : !ov.equip ? '请选择器械'
      : same ? '动作库里已有「' + same.n + '」，可以直接搜索使用' : twin ? '已经有叫「' + twin.n + '」的自定义动作' : '';
    if (ov.error) { renderOverlay(); return; }
    const entry = { k: key, n: name, p: ov.part, e: ov.equip };
    const old = ov.edit && customList.find(c => c.k === key);
    if (old?.sd) entry.sides = old.sd;
    const logOpt = LOG_OPTIONS.find(o => o.log === ov.log);
    if (logOpt && logOpt.log !== 'weight_reps') entry.log = logOpt.log;
    if (logOpt && logOpt.load !== 'total') entry.load = logOpt.load;
    if (old && (old.lt || "weight_reps") === ov.log && old.ld) entry.load = old.ld;
    const index = customList.findIndex(c => c.k === key);
    syncCustom(index >= 0 ? customList.map(c => c.k === key ? entry : c) : customList.concat(entry));
    bridgeSend('saveCustomExercise', { exercise: entry });
    const ex = resolveEx(key);
    if (ov.back) { chooseExercise(ov.back, ex); return; }
    ui.overlay = ov.edit && ov.detail ? Object.assign({}, ov.detail, { key }) : { type: 'exDetail', key };
    if (ui.mode === 'tabs' && ui.tab === 'library') fillGrouped('lib-right', false);
    renderOverlay();
  }

  function keypadValue(ov) {
    if (ov.field === 'time') return parseTimeText(ov.text);
    if (ov.field === 'distance') return parseDistMeters(ov.text, ov.unit);
    const num = parseFloat(ov.text);
    if (Number.isNaN(num)) return null;
    return ov.field === 'weight' ? Math.max(0, Math.min(5000, Math.round(num * 10))) : Math.max(0, Math.min(999, Math.round(num)));
  }

  function setDraftDistance(s, meters) {
    if (meters > 0) {
      if (s.length < 5) s[4] = '';
      s[5] = meters;
    } else if (s.length > 5) {
      if (s[6] || s[7]) s[5] = 0;
      else s.length = s[4] ? 5 : 4;
    }
  }

  // The sets of this exercise above (dir -1) or below (dir 1) the one being edited. During a workout
  // finished sets keep their recorded values.
  function fillTargets(ov, dir) {
    let sets, index;
    if (ov.target === 'active') {
      const entry = findRowById(ui.model.workout, ov.rowId);
      if (!entry) return [];
      sets = entry.group.sets;
      index = entry.si;
    } else {
      const g = ui.draft.moves[ov.gi];
      if (!g) return [];
      sets = g.sets;
      index = ov.si;
    }
    const picked = dir < 0 ? sets.slice(0, index) : sets.slice(index + 1);
    return ov.target === 'active' ? picked.filter(s => s[3] === 0) : picked;
  }

  function fillButtons(ov) {
    const up = fillTargets(ov, -1).length, down = fillTargets(ov, 1).length;
    if (!up && !down) return '';
    return '<div class="keypad-fill">' +
      '<button type="button" class="btn btn-sm" data-act="padFill" data-dir="-1"' + (up ? '' : ' disabled') + '>↑ 一键向上改' + (up ? ' (' + up + ')' : '') + '</button>' +
      '<button type="button" class="btn btn-sm" data-act="padFill" data-dir="1"' + (down ? '' : ' disabled') + '>↓ 一键向下改' + (down ? ' (' + down + ')' : '') + '</button>' +
    '</div>';
  }

  function fillKeypad(dir) {
    const ov = ui.overlay;
    if (!ov || ov.type !== 'keypad') return;
    const val = keypadValue(ov);
    if (val === null) return;
    const targets = fillTargets(ov, dir);
    commitKeypad(false);
    if (ov.target === 'active') {
      const session = ui.model.workout.session;
      const marks = ui.model.workout.marks || {};
      if (ov.field === 'distance') {
        targets.forEach(s => {
          const cur = (marks[s[0]] && marks[s[0]].d) || 0;
          if (cur !== val) bridgeSend('markSet', { session, id: s[0], d: val });
        });
      } else {
        const index = ov.field === 'weight' ? 1 : 2;
        const op = ov.field === 'weight' ? 'weight' : 'reps';
        targets.forEach(s => {
          if (s[index] !== val) bridgeSend('edit', { session, id: s[0], op, expected: s[index], value: val, token: 0 });
        });
      }
    } else {
      if (ov.field === 'distance') {
        targets.forEach(s => setDraftDistance(s, val));
      } else {
        const index = ov.field === 'weight' ? 1 : 2;
        targets.forEach(s => { s[index] = val; });
      }
      renderTemplateEditor();
    }
  }

  function commitKeypad(switchField) {
    const ov = ui.overlay;
    if (!ov || ov.type !== 'keypad') return;
    const f = ov.field;
    const val = keypadValue(ov);
    if (val !== null) {
      if (ov.target === 'active') {
        if (val !== ov.expected) {
          if (f === 'distance') {
            bridgeSend('markSet', { session: ui.model.workout.session, id: ov.rowId, d: val });
          } else {
            const op = f === 'weight' ? 'weight' : 'reps';
            bridgeSend('edit', { session: ui.model.workout.session, id: ov.rowId, op, expected: ov.expected, value: val, token: 0 });
          }
        }
      } else {
        const s = ui.draft.moves[ov.gi].sets[ov.si];
        if (f === 'distance') setDraftDistance(s, val);
        else s[f === 'weight' ? 1 : 2] = val;
        renderTemplateEditor();
      }
    }
    const fields = ov.fields || ['weight', 'reps'];
    const nextField = switchField && fields.length > 1 ? fields.find(x => x !== f) : null;
    if (!nextField) { closeOverlay(); return; }

    if (ov.target === 'active') {
      const entry = findRowById(ui.model.workout, ov.rowId);
      if (!entry) return closeOverlay();
      const mark = (ui.model.workout.marks || {})[entry.row[0]] || {};
      const rawVal = nextField === 'weight' ? entry.row[1] : nextField === 'distance' ? (mark.d || 0) : entry.row[2];
      const unit = nextField === 'distance' ? (ov.log === 'weight_distance' || (rawVal > 0 && rawVal < 1000) ? 'm' : 'km') : '';
      const text = nextField === 'weight' ? kg(rawVal)
        : nextField === 'time' ? formatSec(rawVal)
        : nextField === 'distance' ? distInputText(rawVal, unit)
        : String(rawVal);
      ui.overlay = {
        type: 'keypad', target: 'active', rowId: ov.rowId, field: nextField, log: ov.log, load: ov.load, sides: ov.sides, side: ov.side, fields, unit,
        expected: rawVal, title: ov.title, text, fresh: true
      };
    } else {
      const s = ui.draft.moves[ov.gi].sets[ov.si];
      const rawVal = nextField === 'weight' ? s[1] : nextField === 'distance' ? (s[5] || 0) : s[2];
      const unit = nextField === 'distance' ? (ov.log === 'weight_distance' || (rawVal > 0 && rawVal < 1000) ? 'm' : 'km') : '';
      const text = nextField === 'weight' ? kg(rawVal)
        : nextField === 'time' ? formatSec(rawVal)
        : nextField === 'distance' ? distInputText(rawVal, unit)
        : String(rawVal);
      ui.overlay = {
        type: 'keypad', target: 'draft', gi: ov.gi, si: ov.si, field: nextField, log: ov.log, load: ov.load, sides: ov.sides, side: '', fields, unit,
        title: ov.title, text, fresh: true
      };
    }
    renderOverlay();
  }

  // ==================== ANDROID WEBVIEW BRIDGE ====================
  // Android deltas retain the history reference. The Harmony host also supports full snapshots.
  window.strengthPatch = function (delta) {
    STATS.normalizeFrame(delta);
    if(T.rehearsal?.receive(delta,true))return;
    if (!ui.booted) { window.Strength.ready(); return; }
    if (delta.workout) {
      if (delta.workout.epoch === ui.model.workout?.epoch && delta.workout.rev < ui.model.workout.rev) return;
      const wasActive = isActive();
      if (!wasActive || delta.workout.endedAt || delta.workout.session !== ui.model.workout.session) {
        return window.strengthUpdate(Object.assign({}, ui.model, delta));
      }
    }
    Object.assign(ui.model, delta);
    if (delta.workout) {
      ui.lastRev = delta.workout.rev;
      render();
      return;
    }
    const pill = document.querySelector('.watch-pill');
    if (pill) {
      pill.classList.toggle('online', !!ui.model.online);
      pill.classList.toggle('offline', !ui.model.online);
    }
    const status = document.getElementById('diagnostic-status');
    if (status) status.textContent = ui.model.status;
    const logs = document.getElementById('diagnostic-logs');
    if (logs && delta.logs) logs.innerHTML = profileLogs();
  };

  window.strengthUpdate = function (frame) {
    if (!frame) return;
    STATS.normalizeFrame(frame);
    if(T.rehearsal?.receive(frame,false))return;
    const wasActive = isActive();
    T.html('frame',frame,ui.model);
    const previousPersonal = ui.model.personal;
    const previousPhotos = JSON.stringify(ui.model.photos || []);
    const previousLibrary = JSON.stringify([ui.model.personal?.customExercises || [],ui.model.personal?.tools?.muscles,ui.model.personal?.tools?.favorites]);
    if (reference && reference.history !== frame.history) reference = null;
    ui.model = frame;
    syncCustom(frame.personal?.customExercises);
    if (PHOTOS) PHOTOS.sync();
    if (THEMES) {
      if (typeof frame.night === 'boolean') THEMES.setNight(frame.night);
      THEMES.apply(frame.personal?.theme);
    }
    const previousCustomMedia = JSON.stringify(customMedia) + customMediaBusy;
    customMedia = frame.customMedia || {};
    customMediaBusy = frame.customMediaBusy || '';
    // Test builds show how custom clips are doing; release builds show them like the catalog's own GIFs.
    document.documentElement.classList.toggle('debug-media', !!frame.debug);
    const customMediaChanged = previousCustomMedia !== JSON.stringify(customMedia) + customMediaBusy;
    T.tutorialFrame(frame);
    const nowActive = isActive();

    if (!ui.booted) {
      ui.booted = true;
      if (nowActive) ui.mode = 'active';
    } else if (!wasActive && nowActive) {
      ui.mode = 'active';
      ui.overlay = null;
    } else if (wasActive && !nowActive && ui.mode === 'active') {
      ui.mode = 'tabs';
      ui.tab = 'train';
      ui.overlay = null;
    }
    // Saved on the watch: offer the same plan update and summary/share as finishing on the phone.
    const watchDone = frame.watchFinished || '';
    if (watchDone && watchDone !== ui.watchSeen && !(ui.overlay && ui.overlay.type === 'watchFinished')) {
      const record = (frame.history || []).find(r => r.session === watchDone);
      if (!record) {
        ui.watchSeen = watchDone;
        bridgeSend('watchFinishedSeen', { session: watchDone });
      } else {
        ui.mode = 'tabs';
        ui.tab = 'history';
        const day = new Date(record.endedAt || Date.now());
        ui.calYear = day.getFullYear();
        ui.calMonth = day.getMonth() + 1;
        ui.selDate = dateKey(day);
        if (INS && INS.active()) INS.reset();
        ui.overlay = { type: 'watchFinished', session: watchDone };
      }
    }

    const gymChanged = JSON.stringify(previousPersonal?.gyms) !== JSON.stringify(frame.personal?.gyms);
    if (gymChanged) {
      if (ui.overlay?.type === 'gyms') ui.overlay.saved?.();
      ui.libLimit = PAGE_SIZE;
      const library = document.getElementById('lib-right');
      if (library) library.scrollTop = 0;
      if (ui.overlay?.type === 'picker') { renderOverlay(); return; }
      const badge = document.querySelector('[data-act="openGyms"] .menu-detail');
      if (badge && frame.personal && ui.mode === 'tabs' && ui.tab === 'profile' &&
          JSON.stringify({...previousPersonal, gyms:frame.personal.gyms}) === JSON.stringify(frame.personal) &&
          previousPhotos === JSON.stringify(frame.photos || [])) {
        badge.textContent = GYMS.current(frame.personal)?.name || '不限场地';
        return;
      }
    }

    // Avoid tearing down an open keypad or picker when background heartbeat/status arrives
    const rev = frame.workout ? frame.workout.rev : -1;
    if (ui.mode === 'tabs' && ui.tab === 'profile' &&
        JSON.stringify(previousPersonal) === JSON.stringify(frame.personal) &&
        previousPhotos === JSON.stringify(frame.photos || [])) {
      const status = document.getElementById('diagnostic-status');
      const logs = document.getElementById('diagnostic-logs');
      if (status) status.textContent = frame.status;
      if (logs) logs.innerHTML = profileLogs();
      const island = document.getElementById('island-status');
      if (island) island.textContent = frame.islandStatus || '';
      const background = document.getElementById('background-status');
      if (background) background.textContent = frame.backgroundStatus || '';
      const sync = document.getElementById('cloud-sync-card');
      if (sync) sync.outerHTML = cloudSyncCard();
      const row = document.getElementById('cloud-sync-row');
      if (row) row.outerHTML = cloudSyncRow();
      return;
    }
    // Nothing on the library page depends on the watch status: redrawing it would reset the list and restart GIFs.
    if (!gymChanged && ui.mode === 'tabs' && ui.tab === 'library' && !(INS && INS.active()) && wasActive === nowActive &&
        previousLibrary === JSON.stringify([frame.personal?.customExercises || [],frame.personal?.tools?.muscles,frame.personal?.tools?.favorites]) && !customMediaChanged) {
      renderRestBar();
      return;
    }
    const keepOverlay = ui.overlay && (ui.overlay.type === 'keypad' || ui.overlay.type === 'picker');
    if (keepOverlay && rev === ui.lastRev) {
      renderRestBar();
      return;
    }
    ui.lastRev = rev;
    render();
  };

  // Custom exercise clips: media events do not bubble, so listen while they travel down.
  // List clips play only while at least a quarter of them is on screen, so a long list never runs many decoders.
  const clipWatcher = 'IntersectionObserver' in window ? new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.isIntersecting) entry.target.play().catch(() => {});
      else entry.target.pause();
    }
  }, { threshold: 0.25 }) : null;
  const clipsIn = node => node.nodeType !== 1 ? [] : node.matches('video.clip-thumb') ? [node] : node.querySelectorAll('video.clip-thumb');
  new MutationObserver(changes => {
    for (const change of changes) {
      for (const node of change.addedNodes) for (const video of clipsIn(node)) {
        if (clipWatcher) clipWatcher.observe(video); else video.play().catch(() => {});
      }
      if (clipWatcher) for (const node of change.removedNodes) for (const video of clipsIn(node)) clipWatcher.unobserve(video);
    }
  }).observe(document.body, { childList: true, subtree: true });

  const clipState = (video, text) => {
    const box = video.parentElement;
    if (box && box.classList.contains('media-clip')) box.dataset.state = text;
  };
  const ERRORS = { 1: '已中止', 2: '网络/读取错误', 3: '解码失败', 4: '格式不支持' };
  document.addEventListener('playing', event => {
    const video = event.target;
    if (video.tagName !== 'VIDEO') return;
    video.dataset.playing = '1';
    video.parentElement.classList.remove('blocked');
    clipState(video, '播放中 · ' + video.videoWidth + '×' + video.videoHeight + ' · ' + (video.duration || 0).toFixed(1) + ' 秒');
  }, true);
  document.addEventListener('pause', event => {
    if (event.target.tagName !== 'VIDEO') return;
    delete event.target.dataset.playing;
    clipState(event.target, '已暂停');
  }, true);
  document.addEventListener('waiting', event => {
    if (event.target.tagName === 'VIDEO') clipState(event.target, '缓冲中');
  }, true);
  document.addEventListener('error', event => {
    const video = event.target;
    if (video.tagName !== 'VIDEO') return;
    const code = video.error ? video.error.code : 0;
    clipState(video, '出错 · ' + (ERRORS[code] || '未知') + (video.error && video.error.message ? ' · ' + video.error.message : ''));
    if (video.parentElement) video.parentElement.classList.add('failed');
  }, true);

  document.addEventListener('submit', function (event) {
    const form = event.target;
    if (!form.dataset.form) return;
    event.preventDefault();
    if (form.dataset.form === 'profile') {
      bridgeSend('saveProfile', Object.assign({ name: form.elements.name.value }, metricValues(form)));
    } else if (form.dataset.form === 'measurement') {
      bridgeSend('editMeasurement', { day: form.dataset.day, values: metricValues(form) });
      closeOverlay();
    } else if (form.dataset.form === 'note') {
      const text = form.elements.text.value.trim();
      const notes = Object.assign({}, ui.model.personal.notes || {});
      if (text) notes[form.dataset.key] = text; else delete notes[form.dataset.key];
      ui.model.personal = Object.assign({}, ui.model.personal, { notes });
      bridgeSend('pinNote', { key: form.dataset.key, text });
      ui.overlay = null;
      render();
    } else if (form.dataset.form === 'cloudSync') {
      const c = ui.model.cloudSync || {};
      const url = form.elements.url.value.trim(), key = form.elements.key.value.trim();
      const token = form.elements.token.value.trim().replace(/^Bearer\s+/i, '');
      const problem = !/^https:\/\/[^\s/?#]+/i.test(url) ? '请填写以 https:// 开头的服务器地址'
        : token && !/^[\x21-\x7E]{16,4096}$/.test(token) ? '网关令牌格式不对，请从 Sites 设置里重新复制'
        : !token && !c.hasToken ? '请填写网关令牌'
        : key && !/^[A-Za-z0-9_-]{32,256}$/.test(key) ? '上传密钥格式不对，请从插件站点重新复制'
        : !key && !c.hasKey ? '请填写上传密钥' : '';
      const note = form.querySelector('.sync-form-error');
      if (problem) { note.textContent = problem; note.hidden = false; return; }
      bridgeSend('cloudSyncSave', { url, key, token, shareTraining: form.elements.shareTraining.checked, enabled: form.elements.enabled.value === '1' });
      form.elements.key.value = '';
      form.elements.token.value = '';
      closeOverlay();
    }
  });

  window.addEventListener('error', function (event) {
    if (event.message) bridgeSend('uiError', { message: String(event.message).slice(0, 300) });
  });
  window.addEventListener('unhandledrejection', function (event) {
    bridgeSend('uiError', { message: String(event.reason).slice(0, 300) });
  });

  window.strengthBack = function () {
    if (T.tutorialBack()) return true;
    if(T.close())return true;
    if (PHOTOS && PHOTOS.back()) return true;
    if (ui.overlay?.type === 'review') { overlayEl.querySelector('.review-sheet').back(); return true; }
    if (ui.overlay?.type === 'gyms') { overlayEl.querySelector('.gym-sheet').back(); return true; }
    if (ui.overlay) { closeOverlay(); return true; }
    if (ui.mode === 'tabs' && INS && INS.active()) return INS.back();
    if (ui.mode === 'tabs' && ui.tab === 'profile' && ui.profilePage) { profileBack(); return true; }
    if (ui.mode === 'editor') { requestLeaveEditor(); return true; }
    if (ui.mode === 'active') { ui.mode = 'tabs'; ui.tab = 'train'; render(); return true; }
    if (ui.tab !== 'train') { ui.tab = 'train'; render(); return true; }
    return false;
  };

  window.strengthShowWorkout = function () {
    T.interruptTutorial();
    if (!isActive()) return;
    ui.overlay = null;
    ui.mode = 'active';
    ui.tab = 'train';
    render();
  };

  // Live 250ms ticker for elapsed workout clock, rest countdown, and inline set timer
  setInterval(function () {
    if (!isActive()) { ui.timer = null; return; }
    const w = ui.model.workout;
    T.tick(w);
    const coach = document.getElementById('coach');
    if (coach) {
      const line = coachLine(w, calcCounts(w).done, Date.now());
      if (coach.textContent !== line) coach.textContent = line;
    }
    const el = document.getElementById('active-elapsed');
    if (el) el.textContent = formatDur(T.elapsed(w));
    const mel = document.getElementById('mini-elapsed');
    if (mel) {
      const c = calcCounts(w);
      mel.textContent = formatDur(T.elapsed(w)) + ' · ' + c.done + '/' + c.total + ' 组';
    }
    if (T.rehearsal && w.restUntil > 0 && w.restUntil-Date.now()<1000) w.restUntil=Date.now()+1000;
    if (w.restUntil > 0 && w.restUntil >= Date.now() - 1500) {
      renderRestBar();
    }
    if (ui.timer && ui.timer.running) {
      const cur = timerCurrentSec(ui.timer);
      const text = formatSec(cur);
      const clock = document.getElementById('inline-timer-clock');
      if (clock) clock.textContent = text;
      const tbtn = document.getElementById('timer-btn-' + ui.timer.rowId);
      if (tbtn && !tbtn.classList.contains('val-timer-mini')) tbtn.textContent = '⏸ ' + text;
      if (ui.timer.mode === 'down' && cur <= 0) {
        ui.timer.elapsedMs = ui.timer.targetSec * 1000;
        ui.timer.running = false;
        if (!ui.timer.alerted) {
          ui.timer.alerted = true;
          try { if (navigator.vibrate) navigator.vibrate([120, 80, 120]); } catch (ignored) {}
        }
        renderActiveWorkout();
      }
    }
  }, 250);

  if (INS) INS.init({
    model: () => ui.model, esc, kg, gifHtml, resolveEx, render, closeOverlay: () => { if (ui.overlay) closeOverlay(); },
    bridge: bridgeSend,
    editNote: (key, text) => { ui.overlay = { type: 'note', key, text }; renderOverlay(); },
    shareImage: (dataUrl, mode) => {
      if (window.Strength && typeof window.Strength.image === 'function') window.Strength.image(dataUrl, mode);
      else { const a = document.createElement('a'); a.href = dataUrl; a.download = '来硬的-训练小结.png'; a.click(); }
    }
  });

  if (PHOTOS) PHOTOS.init({ model: () => ui.model, esc, bridge: bridgeSend, render });

  T.init({ui,metrics:BODY_METRICS,bodyFields,entryMetrics,metricValue,send:bridgeSend,refresh:render,dismiss:closeOverlay,draft:openDraft,brief:formatSetBrief,pad:keypadValue,
    list:()=>customList.concat(LIST),resolve:resolveEx,meta:defaultMetaFor,open:renderOverlay});
  if (window.Strength && typeof window.Strength.ready === 'function') {
    window.Strength.ready();
  } else {
    render();
  }
})();
