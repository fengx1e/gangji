'use strict';
// Stable catalog IDs grouped by required equipment. An empty list of requirements means no special equipment.
window.GangjiEquipment = {
  groups: {
    自由重量: { db: '哑铃', bb: '杠铃套装', plate: '杠铃片', ez: '曲杆', kb: '壶铃', trap: '六角杠', safety: '安全深蹲杠', landmine: '地雷管' },
    训练架与凳: { bench: '平板凳', incline: '可调上斜凳', decline: '下斜凳', rack: '深蹲/卧推架', smith: '史密斯机', preacher: '牧师凳', pull: '单杠', dip: '双杠', captain: '举腿架', roman: '罗马椅', box: '跳箱/踏板' },
    绳索与上肢器械: { cable: '龙门架/绳索站', pulldown: '高位下拉机', lowrow: '坐姿绳索划船机', row: '胸托划船机', highrow: '高位划船机', tbar: 'T杠划船机', press: '坐姿平推机', lyingpress: '仰卧推胸机', upperpress: '上斜推胸机', lowerpress: '下斜推胸机', fly: '蝴蝶机', reverse: '反向飞鸟机', assisted: '引体/双杠助力机', shoulder: '推肩机', lateral: '侧平举机', curl: '二头弯举机', extension: '三头伸展机', dips: '坐姿臂屈伸机', pullover: '直臂下拉机', shrug: '耸肩机' },
    腿臀与核心器械: { legpress: '倒蹬机', seatedpress: '坐姿腿举机', hack: '哈克深蹲机', quad: '腿屈伸机', seatedcurl: '坐姿腿弯举机', lyingcurl: '俯卧腿弯举机', kneelcurl: '跪姿腿弯举机', hip: '臀推机', adduct: '髋内收机', abduct: '髋外展机', kickback: '跪姿后踢腿机', calf: '站姿提踵机', seatcalf: '坐姿提踵机', donkey: '驴式提踵机', belt: '腰带深蹲机', pendulum: '钟摆深蹲机 / V字深蹲机', sissy: '西斯深蹲架', hinge: '罗马尼亚硬拉机', ghd: '臀腿训练器', crunch: '卷腹机', twist: '转体机', back: '背伸机' },
    小器械与功能训练: { band: '弹力带', wheel: '健腹轮', ball: '健身球', med: '药球', trx: '悬挂带', rings: '吊环', roller: '泡沫轴', massage: '筋膜球', stick: '训练棍', slide: '滑盘', wrist: '卷腕器', weight: '负重腰带', nordic: '北欧挺固定器', towel: '毛巾', bag: '背包', rope: '跳绳', battle: '战绳', climb: '攀爬绳', sled: '雪橇', sand: '沙袋', tire: '轮胎', hammer: '大锤', ladder: '敏捷梯', wallbars: '肋木架', hurdle: '小栏架' },
    有氧与场地: { treadmill: '跑步机', bike: '健身单车', bicycle: '自行车', air: '风阻单车', rower: '划船机', elliptical: '椭圆机', climber: '垂直攀爬机', stairs: '爬楼机', arc: '弧线滑步机', ski: '滑雪机', pool: '泳池' },
  },
  // Each alternative is a complete set of equipment permitted by the catalog instructions.
  alternatives: {
    'long-run': ['treadmill'],
    'tempo-run': ['treadmill'],
    'incline-push-up': ['box'],
    'decline-push-up': ['box'],
    'gj_0214': ['box'],
    'gj_0238': ['box'],
    'gj_0270': ['plate'],
    'inverted-row': ['smith'],
    'gj_0282': ['bench'],
    'barbell-box-squats': ['bb rack bench'],
    'dumbbell-feet-elevated-glute-bridge': ['db box'],
    'step-up': ['bench'],
    'gj_0205': ['kb box'],
    'seated-calf-raise': ['db bench plate'],
    'smith-machine-calf-raise': ['smith plate'],
    'deficit-deadlift': ['bb plate'],
    'gj_0109': ['db', 'med'],
    'ex_0641': ['plate', 'db'],
    'crunches': ['plate', 'db', 'med'],
    'bodyweight-russian-twist': ['plate', 'db', 'kb'],
    'decline-otis-up': ['decline plate', 'decline db'],
    'decline-crunch': ['decline plate', 'decline db'],
    'decline-russian-twist': ['decline plate', 'decline db'],
  },
  exercises: {
    '': [
      'long-run', 'tempo-run', 'eccentric-nordic-assisted',
      'ex_0641',
      'gj_0262', 'gj_0216', 'gj_0217', 'push-up',
      'push-up-plus', 'gj_0332', 'ex_0725', 'wide-push-up',
      'archer-push-up', 'gj_0274', 'ex_0699', 'gj_0335',
      'gj_0280', 'wide-push-ups', 'bodyweight-knee-push-ups', 'prone-y-t-raises',
      'supermans', 'gj_0121', 'seated-lateral-neck-flexion-hold', 'pike-push-up',
      'gj_0338', 'gj_0076', 'diamond-push-ups', 'gj_0085',
      'rkc-plank', 'v-up', 'gj_0094', 'hollow-body-hold',
      'gj_0097', 'gj_0098', 'gj_0099', 'gj_0100',
      'lying-straight-leg-raise', 'sit-up', 'gj_0209', 'gj_0343',
      'gj_0221', 'crunches', 'reverse-crunch', 'gj_0222',
      'quadruped-thoracic-rotation', 'ex_0635', 'gj_0105', 'front-plank',
      'gj_0106', 'dead-bug', 'gj_0237', 'hand-plank',
      'elbow-side-plank', 'bicycle-crunches', 'bodyweight-russian-twist', 'bird-dog',
      'ex_3016', 'bodyweight-alternating-lateral-lunge', 'gj_0339', 'gj_0340',
      'pause-squat', 'lunge-sprint', 'forward-lunge', 'single-leg-glute-bridge',
      'single-leg-bound', 'single-leg-hop', 'vertical-jump', 'two-to-one-landing',
      'gj_0316', 'gj_0321', 'quadruped-bent-knee-hip-extension', 'fire-hydrants',
      'gj_0333', 'pogo-hops', 'snap-down-landing', 'pistol-squat',
      'tibialis-raise', 'tuck-jump', 'gj_0293', 'squat-to-calf-raise',
      'jump-squats', 'skater-bound', 'broad-jump', 'bodyweight-hip-abduction',
      'glute-bridge', 'bodyweight-alternating-reverse-lunges', 'gj_0150', 'single-legged-romanian-deadlifts',
      'bodyweight-reverse-lunge', 'cossack-squat', 'gj_0151', 'gj_0208',
      'good-mornings', 'bodyweight-squat', 'bodyweight-squat-to-stand', 'bodyweight-deadlift',
      'gj_0297', 'gj_0351', 'lunge-walking', 'walking-lunge-with-twist',
      'bounds', 'gj_0110', 'assisted-pistol-squat', 'frog-pump',
      'wall-sit', 'hip-hinge-drill', 'jumping-jack', 'burpee',
      'squat-thrusts', 'gj_0218', 'gj_0235', 'gj_0096',
      'gj_0342', 'gj_0223', 'gj_0016', 'open-book-rotation',
      'open-book-rotations', 'gj_0015', 'gj_0239', 'gj_0341',
      'split-squat-isometric-hold', 'gj_0358', 'gj_0319', 'gj_0206',
      'gj_0294', 'gj_0295', 'ex_0795', 'gj_0352',
      'plyometric-push-up-test', 'gj_0023', 'supine-overhead-shoulder-flexion-test', 'seated-shoulder-rolls-scapular-retraction',
      'seated-thoracic-extension-chest-opener', 'gj_0022', 'gj_0179', 'gj_0058',
      'gj_0059', 'cat-camel', 'gj_0037', 'gj_0020',
      'prone-press-up-spinal-extension', 'bodyweight-spinal-jefferson-curl', 'gj_0200', 'gj_0166',
      'gj_0169', 'gj_0170', 'gj_0019', 'seated-chin-tuck-neck-retraction',
      'arm-circles-front-back', 'gj_0021', 'gj_0017', 'gj_0193',
      'standing-wall-shoulder-opening-stretch', 'gj_0038', 'gj_0171', 'seated-wrist-extensor-stretch',
      'seated-wrist-flexor-stretch', 'gj_0018', 'gj_0049', 'gj_0167',
      'gj_0168', 'gj_0024', 'gj_0174', 'seated-pelvic-tilt-anterior-posterior',
      'gj_0183', 'gj_0184', 'gj_0053', 'gj_0060',
      'gj_0187', 'gj_0056', 'gj_0055', 'gj_0057',
      'gj_0188', 'gj_0189', 'gj_0054', 'gj_0190',
      'mountain-climber', 'abdominals-stretch-variation-one', 'abdominals-stretch-variation-three', 'abdominals-stretch-variation-two',
      'pilates-mermaid', 'gj_0195', 'gj_0196', 'gj_0199',
      'gj_0052', 'hip-circles', 'hip-90-90-switches', 'gj_0050',
      'gj_0048', 'worlds-greatest-stretch', 'gj_0025', 'gj_0031',
      'gj_0032', 'gj_0172', 'gj_0173', 'half-kneeling-hip-flexor-rock',
      'single-leg-balance-reach', 'single-leg-balance', 'adductor-groin-stretch', 'seated-ankle-circles',
      'seated-hip-rotation-range-test', 'gj_0177', 'gj_0035', 'gj_0178',
      'gj_0051', 'gj_0180', 'gj_0181', 'gj_0182',
      'leg-swings-front-to-back', 'leg-swings', 'gj_0185', 'gj_0034',
      'gj_0186', 'gj_0191', 'gj_0192', 'gj_0028',
      'gj_0029', 'gj_0030', 'romanian-deadlift-hamstring-sweeps', 'gj_0197',
      'heel-and-toe-walks', 'knee-flexion-extension-range-of-motion', 'knee-to-wall-ankle-dorsiflexion-test', 'gj_0198',
      'spiderman-stretch', 'gj_0033', 'walking-knee-hugs', 'timed-side-hop-test',
      'gj_0027', 'frog-rock-backs', 'gj_0026', 'gj_0201',
      'gj_0211', 'gj_0212', 'hiking', 'gj_0070',
      'bear-crawl', 'shadow-boxing', 'running-cooldown', 'trail-run',
      'running-intervals', 'high-knees-running',
    ],
    'abduct': [
      'machine-hip-abduction',
    ],
    'adduct': [
      'machine-hip-adduction',
    ],
    'air': [
      'assault-bike',
    ],
    'arc': [
      'arc-trainer',
    ],
    'assisted': [
      'gj_0078', 'machine-assisted-pull-up',
    ],
    'back': [
      'machine-back-extension',
    ],
    'bag': [
      'backpack-row', 'backpack-curls',
    ],
    'ball': [
      'stability-ball-feet-elevated-push-up', 'gj_0263', 'gj_0264', 'gj_0102',
      'gj_0103', 'stability-ball-leg-curl', 'gj_0318', 'gj_0281',
      'abdominals-stretch-variation-four',
    ],
    'band': [
      'gj_0273', 'band-seated-pulldown', 'band-row', 'band-straight-arm-pulldown',
      'band-shrug', 'band-pullover', 'band-kneeling-pulldown', 'band-single-arm-lateral-raise',
      'band-lateral-raise', 'gj_0250', 'band-external-rotation', 'band-high-face-pull',
      'band-overhead-press', 'band-tricep-kickbacks', 'band-curl', 'band-wood-chopper',
      'pallof-press', 'gj_0346', 'banded-monster-walk', 'band-good-morning',
      'gj_0315', 'gj_0348', 'band-squat', 'gj_0349',
      'banded-eccentric-tibialis-raise', 'gj_0317', 'gj_0350', 'band-romanian-deadlift',
      'band-pull-through', 'band-glute-bridge', 'banded-clamshell', 'gj_0326',
      'band-hip-abduction', 'band-shoulder-dislocates', 'band-internal-rotation-endurance-test', 'banded-ankle-dorsiflexion-mobilization',
    ],
    'band bench': [
      'band-leg-curl', 'gj_0347', 'gj_0325',
    ],
    'band dip': [
      'gj_0014',
    ],
    'band pull': [
      'band-assisted-pull-up',
    ],
    'battle': [
      'gj_0334', 'battle-ropes',
    ],
    'bb': [
      'barbell-floor-press', 'underhand-barbell-row', 'pendlay-row', 'snatch-grip-high-pull',
      'barbell-bent-over-row-overhand', 'barbell-bent-over-row', 'snatch-pull', 'barbell-shrug',
      'yates-row', 'bradford-press', 'barbell-front-raise', 'barbell-rear-delt-row',
      'barbell-upright-row', 'gj_0153', 'reverse-grip-barbell-curl', 'wide-grip-barbell-curl',
      'barbell-curl', 'close-grip-barbell-curl', 'barbell-drag-curl', 'press-sit-up',
      'gj_0108', 'barbell-forward-lunges', 'push-jerk', 'gj_0356',
      'hang-snatch', 'hang-clean', 'hang-power-clean', 'snatch-grip-deadlift',
      'barbell-hack-squat', 'barbell-muscle-snatch', 'barbell-snatch', 'barbell-clean-and-jerk',
      'barbell-stiff-leg-deadlifts', 'barbell-deadlift', 'barbell-romanian-deadlift', 'barbell-clean-and-press',
      'barbell-glute-bridge', 'barbell-walking-lunge', 'barbell-power-snatch', 'gj_0142',
      'sumo-deadlift', 'split-jerk', 'power-clean', 'gj_0008',
      'gj_0236', 'gj_0011',
    ],
    'bb band rack': [
      'barbell-banded-back-squat',
    ],
    'bb bench': [
      'barbell-pullover', 'lying-cambered-barbell-row', 'gj_0241', 'straight-bar-bench-mid-row',
      'gj_0303', 'seal-row', 'barbell-skullcrusher', 'barbell-wrist-curl',
      'barbell-hip-thrust',
    ],
    'bb box': [
      'barbell-front-rack-step-up-knee-drive', 'deficit-deadlift', 'barbell-spinal-jefferson-curl',
    ],
    'bb landmine': [
      'barbell-landmine-row', 'single-arm-landmine-row', 'landmine-t-bar-rows', 'meadows-row',
      'single-arm-landmine-press', 'landmine-press', 'gj_0007', 'gj_0229',
    ],
    'bb plate': [
      'deficit-barbell-romanian-deadlift',
    ],
    'bb preacher': [
      'gj_0164',
    ],
    'bb rack': [
      'barbell-behind-the-back-30-degree-shrug', 'foot-assisted-pull-up', 'gj_0132', 'barbell-overhead-press',
      'behind-the-neck-press', 'gj_0082', 'gj_0286', 'barbell-split-squat',
      'barbell-lunge', 'front-squat', 'barbell-reverse-lunge', 'ex_0044',
      'barbell-rack-pull', 'barbell-squat', 'barbell-thruster', 'gj_0207',
      'gj_0292', 'zercher-squat', 'gj_0290', 'gj_0291',
    ],
    'bb rack bench': [
      'gj_0005', 'gj_0275', 'barbell-bench-press', 'reverse-grip-barbell-bench-press',
      'wide-grip-barbell-bench-press', 'seated-barbell-military-press', 'jm-press', 'barbell-close-grip-bench-press',
      'barbell-bulgarian-split-squat',
    ],
    'bb rack box': [
      'single-leg-barbell-squat', 'barbell-box-squats', 'barbell-step-up-knee-drive',
    ],
    'bb rack decline': [
      'decline-barbell-bench-press',
    ],
    'bb rack incline': [
      'barbell-incline-bench-press', 'barbell-high-incline-bench-press', 'gj_0260',
    ],
    'belt': [
      'belt-squat',
    ],
    'bench': [
      'incline-push-up', 'wide-incline-push-up', 'close-grip-incline-push-up', 'decline-push-up',
      'neck-extension', 'bench-dips', 'gj_0214', 'gj_0104',
      'gj_0219', 'gj_0344', 'gj_0345', 'gj_0238',
      'bench-dragon-flag', 'b-stance-hip-thrust', 'reverse-hyperextension', 'single-leg-hip-thrust',
      'bulgarian-split-squat', 'gj_0071', 'copenhagen-plank', 'thomas-test-hip-extension',
    ],
    'bench box': [
      'bodyweight-donkey-calf-raise',
    ],
    'bicycle': [
      'gj_0213',
    ],
    'bike': [
      'indoor-cycling-spin', 'steady-state-ride', 'cycling-sprint', 'cycling-cooldown',
      'cycling-warmup', 'hill-climb-repeats', 'cycling-intervals',
    ],
    'box': [
      'incline-push-up-depth-jump', 'bodyweight-elevated-push-up', 'gj_0270', 'single-leg-step-down',
      'gj_0282', 'bent-knee-soleus-raise', 'eccentric-calf-lowers', 'bodyweight-step-up',
      'bodyweight-deficit-reverse-lunge', 'step-up', 'bodyweight-box-squat', 'box-jump',
      'gj_0064', 'step-down-to-balance', 'gj_0194',
    ],
    'cable': [
      'floor-seated-underhand-single-arm-pulldown',
      'single-arm-cable-fly', 'cable-standing-single-arm-chest-press', 'cable-chest-press', 'cable-low-to-high-fly',
      'cable-pec-fly', 'cable-high-to-low-fly', 'straight-arm-rope-pulldown-light', 'cable-single-arm-underhand-grip-row',
      'cable-supinating-row', 'straight-arm-lat-pulldown', 'cable-rope-pullover', 'cable-single-arm-neutral-grip-row',
      'cable-row-bar-standing-row', 'cable-30-degree-shrug', 'gj_0253', 'gj_0257',
      'cable-rope-upright-row', 'leaning-cable-lateral-raise', 'cable-rope-kneeling-face-pull', 'cable-seated-rope-face-pull',
      'cable-bar-face-pull', 'cable-single-arm-rear-delt-row', 'cable-overhead-press', 'gj_0003',
      'cable-front-raise', 'cable-low-single-arm-lateral-raise', 'gj_0001', 'cable-crossover-rear-delt-fly',
      'gj_0313', 'cable-upright-row', 'cable-external-rotation', 'machine-face-pulls',
      'machine-cable-v-bar-push-downs', 'cable-rope-pushdown', 'cable-rope-hammer-curl', 'cable-overhead-tricep-press',
      'cable-tricep-kickback', 'cable-single-arm-rope-pushdown', 'cross-body-cable-tricep-extension', 'single-arm-overhead-cable-extension',
      'cable-bar-pushdown', 'cable-overhead-straight-bar-extensions', 'ex_0190', 'reverse-grip-tricep-pushdown',
      'gj_0165', 'cable-bar-curl', 'cable-bar-reverse-grip-curl', 'cable-wrist-curl',
      'bayesian-curl', 'cable-rope-overhead-tricep-extension', 'ex_0226', 'cable-standing-low-to-high-wood-chopper',
      'standing-cable-chop', 'cable-wood-chopper', 'cable-chop', 'cable-side-bend',
      'cable-pallof-press', 'kneeling-cable-crunch', 'standing-cable-hip-abduction', 'cable-hip-abduction',
      'cable-kickback', 'gj_0002', 'cable-pull-through', 'ex_0168',
    ],
    'cable bench': [
      'cable-bench-press', 'cable-bench-chest-fly', 'ex_1642', 'ex_1643',
      'cable-bench-straight-leg-kickback',
    ],
    'cable decline': [
      'cable-decline-bench-press',
    ],
    'cable incline': [
      'cable-incline-bench-press', 'cable-single-arm-high-row-bench-supported',
    ],
    'cable preacher': [
      'ex_1633',
    ],
    'calf': [
      'standing-calf-raise-machine-shrug', 'standing-calf-raise-machine',
    ],
    'captain': [
      'captains-chair-knee-raise', 'gj_0095',
    ],
    'climb': [
      'gj_0115',
    ],
    'climber': [
      'versaclimber',
    ],
    'crunch': [
      'machine-crunch',
    ],
    'curl': [
      'gj_0157', 'machine-preacher-curl',
    ],
    'db': [
      'gj_0265', 'dumbbell-close-grip-push-up', 'floor-press', 'gj_0268',
      'dumbbell-row-bilateral', 'dumbbell-neutral-grip-bent-over-row', 'gj_0248', 'dumbbell-shrug',
      'dumbbell-superman', 'front-raise-and-pullover', 'leaning-single-arm-dumbbell-lateral-raise', 'lying-single-arm-lateral-raise',
      'gj_0004', 'lateral-raise-to-front-raise', 'side-plank-lateral-raise', 'dumbbell-rear-delt-fly',
      'gj_0123', 'dumbbell-single-arm-upright-row', 'gj_0327', 'gj_0329',
      'cuban-press', 'dumbbell-lateral-raise', 'dumbbell-push-press', 'dumbbell-front-raise',
      'dumbbell-turkish-get-up', 'gj_0129', 'dumbbell-upright-row', 'gj_0249',
      'z-press', 'devil-press', 'standing-alternating-dumbbell-overhead-press', 'dumbbell-single-arm-neutral-overhead-press',
      'single-arm-dumbbell-overhead-press', 'standing-neutral-grip-dumbbell-overhead-press', 'standing-dumbbell-overhead-press', 'overhead-hold-with-load',
      'gj_0152', 'cross-body-hammer-curl', 'alternating-hammer-curl', 'zottman-curl',
      'dumbbell-tricep-kickback', 'gj_0072', 'gj_0074', 'ex_0285',
      'dumbbell-farmer-carry', 'gj_0087', 'dumbbell-curl', 'dumbbell-hammer-curl',
      'dumbbell-standing-single-arm-curl', 'dumbbell-standing-single-arm-hammer-curl', 'gj_0084', 'loaded-wrist-extensor-eccentric',
      'loaded-wrist-flexor-eccentric', 'dumbbell-situp', 'dumbbell-side-bend', 'dumbbell-side-plank',
      'dumbbell-suitcase-carry', 'dumbbell-windmill', 'dead-bug-weighted',
      'gj_0353', 'gj_0354', 'kickstand-dumbbell-romanian-deadlift', 'dumbbell-alternating-forward-lunge',
      'dumbbell-goblet-alternating-curtsy-lunge', 'single-leg-dumbbell-romanian-deadlift', 'single-arm-dumbbell-snatch', 'gj_0359',
      'dumbbell-single-arm-clean-and-press', 'dumbbell-cross-body-romanian-deadlift', 'dumbbell-lateral-lunge', 'man-maker',
      'gj_0145', 'dumbbell-front-squat', 'dumbbell-front-squat-tempo', 'dumbbell-reverse-lunge',
      'dumbbell-cossack-squat', 'gj_0284', 'gj_0203', 'dumbbell-good-morning',
      'dumbbell-squat', 'dumbbell-thruster', 'dumbbell-stiff-leg-deadlift', 'dumbbell-sumo-squat',
      'dumbbell-deadlift', 'gj_0364', 'dumbbell-walking-lunges', 'dumbbell-overhead-squat',
      'hip-hinge-speed-romanian-deadlift', 'dumbbell-goblet-split-squat', 'dumbbell-goblet-forward-lunge', 'dumbbell-goblet-reverse-lunge',
      'dumbbell-goblet-squat', 'hamstring-curl', 'single-leg-standing-calf-raise', 'gj_0013',
      'dumbbell-spinal-jefferson-curl', 'dumbbell-halo',
    ],
    'db bench': [
      'dumbbell-single-arm-chest-press', 'single-arm-dumbbell-bench-press', 'dumbbell-bench-press', 'neutral-grip-dumbbell-bench-press',
      'dumbbell-chest-fly', 'dumbbell-pullover', 'gj_0240', 'dumbbell-row-unilateral',
      'dumbbell-single-arm-row', 'dumbbell-seated-shrug', 'dumbbell-seated-lateral-raises', 'dumbbell-seated-full-lateral-raise',
      'dumbbell-seated-rear-delt-fly', 'dumbbell-seated-overhead-press', 'arnold-press', 'dumbbell-skullcrusher',
      'dumbbell-wrist-extension', 'controlled-forearm-pronation-supination', 'gj_0269', 'dumbbell-wrist-curl',
      'dumbbell-concentration-curl', 'single-arm-tricep-extension', 'seated-dumbbell-curl', 'dumbbell-seated-overhead-tricep-extension',
      'tate-press', 'dumbbell-leg-curl', 'dumbbell-single-leg-hip-thrust', 'dumbbell-bulgarian-split-squat',
      'dumbbell-tibialis-raise', 'gj_0323', 'dumbbell-goblet-bulgarian-split-squat', 'dumbbell-figure-four-heels-elevated-hip-thrust',
      'dumbbell-heels-elevated-hip-thrust', 'dumbbell-feet-elevated-glute-bridge',
    ],
    'db bench box': [
      'seated-calf-raise',
    ],
    'db box': [
      'front-foot-elevated-split-squat', 'dumbbell-single-leg-calf-raise', 'dumbbell-step-up-low', 'dumbbell-step-up-high',
      'deficit-dumbbell-romanian-deadlift', 'gj_0175',
    ],
    'db decline': [
      'dumbbell-decline-bench-press', 'dumbbell-decline-chest-fly', 'dumbbell-decline-skullcrusher', 'dumbbell-decline-crunch-behind-head',
    ],
    'db dip': [
      'weighted-parallel-bar-straight-leg-raise',
    ],
    'db incline': [
      'dumbbell-incline-bench-press', 'incline-dumbbell-fly-with-twist', 'dumbbell-incline-chest-fly', 'dumbbell-neutral-high-incline-bench-press',
      'dumbbell-incline-row', 'gj_0242', 'gj_0308', 'chest-supported-dumbbell-row',
      'single-arm-incline-lateral-raise', 'dumbbell-incline-front-raise', 'anti-gravity-press', 'dumbbell-lying-single-arm-rear-lateral-raise',
      'prone-lateral-raises', 'dumbbell-laying-reverse-fly', 'dumbbell-incline-curl', 'dumbbell-incline-hammer-curl',
      'dumbbell-single-arm-incline-bench-preacher-curl', 'spider-curl',
    ],
    'db plate': [
      'heel-elevated-dumbbell-front-squat',
    ],
    'db preacher': [
      'gj_0154', 'dumbbell-preacher-curl', 'dumbbell-hammer-preacher-curl',
    ],
    'db roman': [
      'dumbbell-back-extension',
    ],
    'db sissy': [
      'machine-goblet-sissy-squat',
    ],
    'decline': [
      'decline-sit-up', 'decline-crunch', 'decline-russian-twist', 'decline-otis-up',
    ],
    'dip': [
      'parralel-bar-dips', 'parallel-bar-support-hold', 'l-sit-hold-parallel-bars', 'dip-bar-knee-raise',
      'gj_0075',
    ],
    'dip weight plate': [
      'gj_0086',
    ],
    'dips': [
      'machine-dips',
    ],
    'donkey': [
      'gj_0204',
    ],
    'elliptical': [
      'elliptical',
    ],
    'extension': [
      'machine-tricep-extension',
    ],
    'ez': [
      'gj_0277', 'gj_0251', 'gj_0252', 'gj_0307',
      'gj_0312', 'ez-bar-upright-row', 'gj_0091', 'gj_0161',
      'gj_0092', 'gj_0093', 'gj_0081', 'gj_0367',
    ],
    'ez bench': [
      'gj_0276', 'gj_0301', 'gj_0302', 'ez-bar-skullcrusher',
      'gj_0278',
    ],
    'ez decline': [
      'gj_0261',
    ],
    'ez incline': [
      'gj_0259', 'gj_0163',
    ],
    'ez preacher': [
      'ez-bar-reverse-preacher-curl', 'ez-bar-preacher-curl',
    ],
    'fly': [
      'machine-pec-fly',
    ],
    'ghd': [
      'ex_3193',
    ],
    'hack': [
      'reverse-hack-squat', 'gj_0202', 'machine-hack-squat',
    ],
    'hammer tire': [
      'ex_1496',
    ],
    'highrow': [
      'hammer-strength-high-row', 'hammer-strength-single-arm-high-row',
    ],
    'hinge': [
      'lever-romanian-deadlift-plate-loaded',
    ],
    'hip': [
      'machine-hip-thrust', 'gj_0324',
    ],
    'hurdle': [
      'gj_0065',
    ],
    'kb': [
      'gj_0266', 'gj_0320', 'kettlebell-floor-press', 'gj_0271',
      'plyometric-kettlebell-push-up', 'kettlebell-row', 'kettlebell-single-arm-row', 'gj_0299',
      'kettlebell-gorilla-row', 'kettlebell-renegade-rows', 'kettlebell-shrug', 'gj_0122',
      'gj_0125', 'gj_0126', 'gj_0127', 'gj_0328',
      'gj_0128', 'gj_0243', 'gj_0330', 'gj_0088',
      'kettlebell-push-press', 'kettlebell-front-raise', 'gj_0230', 'gj_0130',
      'gj_0141', 'gj_0231', 'single-arm-kettlebell-military-press-to-side', 'two-arm-kettlebell-military-press',
      'gj_0155', 'gj_0073', 'gj_0156', 'kettlebell-farmers-carry',
      'gj_0089', 'kettlebell-curl', 'gj_0158', 'gj_0272',
      'gj_0159', 'gj_0080', 'kettlebell-goblet-curl',
      'turkish-get-up', 'kettlebell-turkish-get-up', 'kettlebell-suitcase-carry', 'kettlebell-windmill',
      'gj_0355', 'kettlebell-alternating-curtsy-lunge', 'gj_0283', 'gj_0360',
      'gj_0361', 'gj_0134', 'gj_0135', 'gj_0136',
      'gj_0137', 'double-kettlebell-clean-and-press', 'gj_0139', 'gj_0365',
      'gj_0009', 'gj_0010', 'gj_0147', 'gj_0287',
      'kettlebell-swing', 'gj_0140', 'kettlebell-thruster', 'kettlebell-sumo-deadlift',
      'gj_0366', 'kettlebell-romanian-deadlift', 'kettlebell-walking-lunges', 'gj_0148',
      'gj_0149', 'kettlebell-goblet-squat', 'prying-goblet-squat', 'goblet-squat-prying-hold',
      'kettlebell-halo',
    ],
    'kb bench': [
      'kettlebell-bench-press', 'kettlebell-row-single', 'gj_0300', 'kettlebell-seated-overhead-press',
      'gj_0079', 'gj_0090', 'gj_0160', 'gj_0146',
      'gj_0205', 'kettlebell-hip-thrust', 'kettlebell-assisted-bulgarian-split-squat',
    ],
    'kb box': [
      'single-leg-kettlebell-romanian-deadlift-deficit', 'kettlebell-calf-raise', 'kettlebell-spinal-jefferson-curl', 'gj_0176',
    ],
    'kb incline': [
      'kettlebell-incline-bench-press', 'gj_0256',
    ],
    'kickback': [
      'glute-kickback-machine',
    ],
    'kneelcurl': [
      'ex_0582',
    ],
    'ladder': [
      'gj_0068',
    ],
    'lateral': [
      'gj_0309', 'machine-lateral-raise', 'gj_0310',
    ],
    'legpress': [
      'machine-45-degree-single-leg-press', 'machine-leg-press', 'gj_0288', 'gj_0296',
      'leg-press-calf-raise', 'gj_0298',
    ],
    'lowerpress': [
      'decline-machine-chest-press',
    ],
    'lowrow': [
      'machine-seated-cable-row', 'cable-seated-single-arm-row', 'wide-grip-seated-cable-row',
    ],
    'lyingcurl': [
      'cable-single-leg-laying-leg-curl', 'lying-leg-curl',
    ],
    'lyingpress': [
      'lever-lying-chest-press-plate-loaded',
    ],
    'massage': [
      'gj_0047',
    ],
    'med': [
      'gj_0066', 'medicine-ball-throw', 'gj_0336', 'gj_0337',
      'wall-ball',
    ],
    'nordic': [
      'nordic-hamstring-curl',
    ],
    'pendulum': [
      'hammer-strength-v-squat',
      'pendulum-squat-v-squat',
    ],
    'plate': [
      'gj_0279', 'plate-front-raise', 'plate-pinch', 'gj_0109',
      'plate-forward-lunge',
    ],
    'plate bench': [
      'gj_0304',
    ],
    'plate bench towel': [
      'neck-curl',
    ],
    'pool': [
      'backstroke-swim', 'swim-sprint-intervals', 'swim-pull-drill', 'swim-kick-drill',
      'freestyle-swim', 'breaststroke-swim', 'butterfly-swim',
    ],
    'press': [
      'hammer-strength-iso-lateral-bench-press', 'machine-chest-press',
    ],
    'pull': [
      'gj_0083', 'l-sit-pull-up', 'gj_0111', 'gj_0220',
      'muscle-up', 'chin-ups', 'gj_0228', 'wide-grip-pull-up',
      'neutral-grip-pull-up', 'gj_0232', 'gj_0114', 'pull-ups',
      'gj_0116', 'gj_0117', 'gj_0118', 'scapular-pull-up',
      'gj_0119', 'dead-hang', 'gj_0233', 'hanging-leg-raise',
      'toes-to-bar', 'gj_0107', 'hanging-knee-raises', 'gj_0234',
    ],
    'pulldown': [
      'ex_0007',
      'lever-lateral-wide-pulldown', 'single-arm-lat-pulldown', 'gj_0112', 'wide-grip-lat-pulldown',
      'neutral-grip-lat-pulldown', 'narrow-pulldown', 'gj_0120', 'machine-pulldown',
      'lat-pulldown',
    ],
    'pullover': [
      'machine-lat-pullover',
    ],
    'quad': [
      'gj_0314', 'machine-plate-loaded-leg-extension', 'machine-leg-extension',
    ],
    'rack': [
      'reverse-grip-incline-push-up', 'inverted-row',
    ],
    'reverse': [
      'reverse-pec-deck',
    ],
    'rings': [
      'gj_0267', 'gj_0227', 'gj_0077', 'gj_0113',
      'gj_0246', 'gj_0226', 'gj_0247', 'gj_0224',
      'gj_0225',
    ],
    'roller': [
      'thoracic-extension-over-foam-roller', 'gj_0046', 'gj_0045', 'gj_0044',
      'gj_0043', 'gj_0041', 'gj_0039', 'gj_0040',
      'gj_0042',
    ],
    'roman': [
      'machine-45-degree-back-extension', 'back-extension', 'roman-chair-45-degree-side-bend', 'single-leg-back-extension',
      'gj_0357',
    ],
    'rope': [
      'gj_0069', 'jump-rope',
    ],
    'row': [
      'hammer-strength-iso-lateral-row', 'hammer-strength-single-arm-iso-lateral-row', 'machine-underhand-row', 'machine-neutral-row',
      'gj_0255',
    ],
    'rower': [
      'rowing-sprint', 'rowing-machine-steady-state', 'rowing-intervals',
    ],
    'safety rack': [
      'gj_0006',
    ],
    'sand': [
      'gj_0331',
    ],
    'seatcalf': [
      'machine-seated-calf-raises', 'calf-raise-seated',
    ],
    'seatedcurl': [
      'seated-leg-curl',
    ],
    'seatedpress': [
      'single-leg-press', 'machine-horizontal-leg-press', 'horizontal-leg-press-calf-press',
    ],
    'shoulder': [
      'gj_0124', 'selectorized-overhead-press-machine', 'machine-front-military-press',
    ],
    'shrug': [
      'gj_0306',
    ],
    'sissy': [
      'sissy-squat',
    ],
    'ski': [
      'ski-erg',
    ],
    'sled': [
      'sled-pull', 'gj_0258', 'sled-push',
    ],
    'slide': [
      'body-saw', 'slider-leg-curl', 'slider-adductor-slide',
    ],
    'smith': [
      'smith-machine-bent-over-row', 'gj_0244', 'smith-machine-standing-shrugs', 'gj_0305',
      'gj_0143', 'smith-machine-front-squat', 'gj_0144', 'gj_0362',
      'smith-machine-squat', 'smith-machine-sumo-romanian-deadlift', 'gj_0363',
    ],
    'smith bench': [
      'smith-machine-bench-press', 'smith-machine-single-arm-shoulder-press-seated-side-on', 'smith-machine-seated-overhead-press', 'smith-machine-close-grip-bench-press',
      'smith-machine-bulgarian-split-squat', 'gj_0322',
    ],
    'smith box': [
      'smith-machine-calf-raise',
    ],
    'smith decline': [
      'smith-machine-decline-bench-press',
    ],
    'smith incline': [
      'smith-machine-incline-bench-press', 'gj_0254', 'smith-machine-overhead-press',
    ],
    'stairs': [
      'stair-climber',
    ],
    'stick': [
      'broomstick-pass-throughs',
    ],
    'tbar': [
      'machine-plate-loaded-t-bar-row', 'chest-supported-t-bar-row',
    ],
    'tire': [
      'ex_2459',
    ],
    'towel': [
      'towel-doorframe-row', 'towel-isometric-curls', 'towel-slide-leg-curl',
    ],
    'towel pull': [
      'towel-hang',
    ],
    'trap': [
      'trap-bar-shrug', 'trap-bar-carry', 'trap-bar-deadlift',
    ],
    'treadmill': [
      'incline-treadmill-walk', 'treadmill-run',
    ],
    'trx': [
      'suspension-single-leg-chest-press', 'suspension-single-arm-chest-press', 'suspension-atomic-push-up', 'suspension-chest-press',
      'suspension-clock-press', 'suspension-chest-fly', 'suspension-feet-elevated-push-up', 'suspension-single-arm-row',
      'suspension-power-pull', 'suspension-row', 'suspension-inverted-row', 'suspension-i-raise',
      'suspension-t-fly', 'suspension-w-fly', 'suspension-y-raise', 'suspension-inverted-shoulder-press',
      'suspension-split-fly', 'suspension-shoulder-scarecrow', 'suspension-face-pull', 'suspension-inverted-biceps-curl',
      'suspension-single-arm-biceps-curl', 'suspension-biceps-curl', 'suspension-reverse-biceps-curl', 'suspension-standing-triceps-extension',
      'suspension-kneeling-triceps-extension', 'suspension-side-plank', 'suspension-pike', 'suspension-resisted-rotation',
      'suspension-knee-tuck', 'suspension-high-plank', 'suspension-body-saw', 'suspension-kneeling-rollout',
      'suspension-crossing-balance-lunge', 'suspension-lunge', 'gj_0289', 'suspension-burpee',
      'suspension-squat', 'suspension-squat-row', 'suspension-hamstring-curl', 'suspension-hip-press',
      'suspension-assisted-lateral-lunge', 'suspension-assisted-single-leg-squat', 'suspension-assisted-single-leg-hinge', 'suspension-assisted-reverse-lunge',
      'suspension-assisted-jump-squat', 'suspension-assisted-hip-hinge', 'suspension-chest-stretch', 'suspension-mountain-climber',
      'suspension-half-kneeling-hip-flexor-stretch', 'suspension-sprinter-start', 'suspension-hamstring-stretch',
    ],
    'twist': [
      'selectorized-torso-rotation-machine',
    ],
    'upperpress': [
      'lever-incline-single-arm-chest-press', 'incline-machine-chest-press',
    ],
    'wallbars': [
      'gj_0215',
    ],
    'weight pull plate': [
      'weighted-pull-ups',
    ],
    'wheel': [
      'gj_0101',
    ],
    'wrist plate': [
      'wrist-roller',
    ],
  }
};
