'use strict';

/**
 * Multi-day programs for the 课表库, written by 来硬的 as common, well-known training structures (full body A/B,
 * upper/lower, push/pull/legs, 5×5 linear, waves, circuits). Not a copy of any named commercial program.
 * Each day: [name, moves, {circuit: n}?]; each move: [key, sets, min reps, max reps, % of 1RM?]; for timed exercises
 * min = max = seconds. `cycle` names a week scheme of coach-tools.js (T.cycles); `rules` sets a move's progression
 * rule (coach.js parseRule) by key.
 * Loaded by phone.html as window.LaiyingdePrograms and by node tests through module.exports.
 */
(function (root) {
  const P = [
    { id: 'novice-ab', name: '新手全身 A/B', level: '新手', goal: '综合', days: 3, minutes: 40, equip: '健身房', rest: 120,
      rules: { 'lyd_0569': 'double:2.5:3:10', 'lyd_0060': 'double:2.5:3:10', 'lyd_0149': 'double:2.5:3:10',
        'lyd_0575': 'double:2.5:3:10', 'lyd_0251': 'double:2.5:3:10' },
      note: '每周三练，A、B 交替。先把动作做标准；杠铃动作已设双重渐进：每组做满上限次数再加 2.5 kg。',
      plans: [
        ['全身 A', [['lyd_0569', 3, 5, 8], ['lyd_0060', 3, 5, 8], ['lyd_0149', 3, 6, 10], ['lyd_0212', 2, 10, 15], ['lyd_0401', 3, 30, 30]]],
        ['全身 B', [['lyd_0575', 3, 6, 10], ['lyd_0251', 3, 5, 8], ['lyd_0182', 3, 8, 12], ['lyd_0443', 3, 10, 12], ['lyd_0383', 3, 12, 15]]]] },
    { id: 'novice-db', name: '新手哑铃全身', level: '新手', goal: '综合', days: 3, minutes: 30, equip: '哑铃', rest: 90,
      note: '一对可调哑铃加一张平板凳即可。每周三练，A、B 交替。',
      plans: [
        ['哑铃全身 A', [['lyd_0514', 3, 8, 12], ['lyd_0038', 3, 8, 12], ['lyd_0105', 3, 8, 12], ['lyd_0212', 2, 12, 15], ['lyd_0300', 2, 10, 12]]],
        ['哑铃全身 B', [['lyd_0505', 3, 8, 12], ['lyd_0230', 3, 8, 12], ['lyd_0092', 3, 10, 12], ['lyd_0487', 2, 8, 10], ['lyd_0292', 2, 10, 12]]]] },
    { id: 'home-bw', name: '徒手居家', level: '新手', goal: '综合', days: 3, minutes: 25, equip: '徒手', rest: 60,
      note: '不需要器械。做到上限次数仍轻松时，换更难的变式，例如上斜俯卧撑换成俯卧撑。',
      plans: [
        ['徒手 A', [['lyd_0623', 3, 15, 20], ['lyd_0025', 3, 8, 15], ['lyd_0610', 3, 12, 15], ['lyd_0612', 3, 10, 12], ['lyd_0401', 3, 30, 30]]],
        ['徒手 B', [['lyd_0451', 3, 10, 12], ['lyd_0001', 3, 10, 15], ['lyd_0463', 3, 10, 12], ['lyd_0959', 3, 15, 20], ['lyd_0383', 3, 15, 20]]]] },
    { id: 'machine-ab', name: '器械入门全身', level: '新手', goal: '增肌', days: 3, minutes: 30, equip: '固定器械', rest: 90,
      note: '以固定器械和绳索为主，轨迹固定，适合刚进健身房。',
      plans: [
        ['器械 A', [['lyd_0443', 3, 10, 12], ['lyd_0044', 3, 10, 12], ['lyd_0182', 3, 10, 12], ['lyd_0608', 2, 12, 15], ['lyd_0334', 2, 12, 15]]],
        ['器械 B', [['lyd_0442', 3, 10, 12], ['lyd_0128', 3, 10, 12], ['lyd_0008', 3, 10, 12], ['lyd_0209', 2, 12, 15], ['lyd_0425', 3, 12, 15]]]] },
    { id: 'express', name: '30 分钟快练', level: '新手', goal: '综合', days: 3, minutes: 20, equip: '健身房', rest: 60,
      note: '时间紧时的全身训练，每个动作三组，休息一分钟。',
      plans: [
        ['快练 A', [['lyd_0514', 3, 10, 12], ['lyd_0038', 3, 10, 12], ['lyd_0105', 3, 10, 12], ['lyd_0401', 2, 40, 40]]],
        ['快练 B', [['lyd_0505', 3, 10, 12], ['lyd_0025', 3, 10, 15], ['lyd_0182', 3, 10, 12], ['lyd_0383', 2, 15, 20]]]] },
    { id: 'linear-5x5', name: '5×5 线性力量', level: '新手', goal: '力量', days: 3, minutes: 50, equip: '杠铃', rest: 180,
      rules: { 'lyd_0569': 'linear:2.5:3:10', 'lyd_0060': 'linear:2.5:3:10', 'lyd_0149': 'linear:2.5:3:10',
        'lyd_0251': 'linear:2.5:3:10', 'lyd_0572': 'linear:5:3:10' },
      note: '三个杠铃复合动作，每组 5 次。已设好加重规则：每次做满就加 2.5 kg（硬拉 5 kg），连续三次没完成降 10% 再爬。',
      plans: [
        ['力量 A', [['lyd_0569', 5, 5, 5], ['lyd_0060', 5, 5, 5], ['lyd_0149', 5, 5, 5]]],
        ['力量 B', [['lyd_0569', 5, 5, 5], ['lyd_0251', 5, 5, 5], ['lyd_0572', 1, 5, 5]]]] },
    { id: 'upper-lower', name: '上下肢四分化', level: '进阶', goal: '增肌', days: 4, minutes: 50, equip: '健身房', rest: 120,
      note: '每周四练：上、下、休、上、下。A 偏重量，B 偏容量。',
      plans: [
        ['上肢 A', [['lyd_0060', 4, 6, 8], ['lyd_0149', 4, 6, 8], ['lyd_0230', 3, 8, 10], ['lyd_0182', 3, 10, 12], ['lyd_0334', 3, 10, 12], ['lyd_0300', 3, 10, 12]]],
        ['下肢 A', [['lyd_0569', 4, 6, 8], ['lyd_0575', 3, 8, 10], ['lyd_0608', 3, 10, 15], ['lyd_0442', 3, 10, 15], ['lyd_0457', 3, 12, 15]]],
        ['上肢 B', [['lyd_0005', 4, 8, 10], ['lyd_0128', 4, 8, 12], ['lyd_0212', 3, 12, 15], ['lyd_0141', 3, 6, 10], ['lyd_0074', 3, 12, 15], ['lyd_0276', 3, 10, 12]]],
        ['下肢 B', [['lyd_0572', 3, 4, 6], ['lyd_0443', 3, 10, 12], ['lyd_0487', 3, 8, 10], ['lyd_0577', 3, 8, 12], ['lyd_0404', 3, 10, 15]]]] },
    { id: 'db-upper-lower', name: '哑铃上下肢四分化', level: '进阶', goal: '增肌', days: 4, minutes: 35, equip: '哑铃', rest: 90,
      note: '只用哑铃和凳子的四练方案。',
      plans: [
        ['哑铃上肢 A', [['lyd_0038', 4, 8, 10], ['lyd_0092', 4, 8, 10], ['lyd_0249', 3, 8, 10], ['lyd_0212', 3, 12, 15], ['lyd_0300', 3, 10, 12]]],
        ['哑铃下肢 A', [['lyd_0514', 4, 8, 12], ['lyd_0505', 3, 8, 10], ['lyd_0487', 3, 8, 10], ['lyd_0506', 3, 10, 12], ['lyd_0457', 3, 12, 15]]],
        ['哑铃上肢 B', [['lyd_0005', 4, 8, 12], ['lyd_0105', 4, 8, 12], ['lyd_0198', 3, 12, 15], ['lyd_0292', 3, 10, 12], ['lyd_0276', 3, 10, 12]]],
        ['哑铃下肢 B', [['lyd_0490', 4, 8, 10], ['lyd_0458', 3, 8, 10], ['lyd_0434', 3, 10, 12], ['lyd_0449', 3, 10, 12], ['lyd_0383', 3, 15, 20]]]] },
    { id: 'ppl', name: '推拉腿', level: '进阶', goal: '增肌', days: 3, minutes: 40, equip: '健身房', rest: 120,
      note: '每周三练按推、拉、腿轮换；恢复好时可以每周六练，轮两遍。',
      plans: [
        ['推', [['lyd_0060', 4, 6, 10], ['lyd_0005', 3, 8, 12], ['lyd_0230', 3, 8, 12], ['lyd_0212', 3, 12, 15], ['lyd_0334', 3, 10, 15]]],
        ['拉', [['lyd_0141', 3, 6, 10], ['lyd_0149', 3, 6, 10], ['lyd_0128', 3, 10, 12], ['lyd_0198', 3, 12, 15], ['lyd_0300', 3, 10, 12]]],
        ['腿', [['lyd_0569', 4, 6, 10], ['lyd_0575', 3, 8, 10], ['lyd_0443', 3, 10, 12], ['lyd_0442', 3, 10, 15], ['lyd_0457', 3, 12, 15]]]] },
    { id: 'strength-wave', name: '四周波浪力量', level: '进阶', goal: '力量', days: 4, minutes: 35, equip: '杠铃', rest: 180, cycle: 'wave4',
      note: '主项按估算 1RM 的百分比定重量，四周逐周加重后减载。需要近 120 天内有该动作的记录；没有时按计划里的重量。',
      plans: [
        ['深蹲日', [['lyd_0569', 4, 5, 5, 75], ['lyd_0575', 3, 8, 8], ['lyd_0442', 3, 10, 12]]],
        ['卧推日', [['lyd_0060', 4, 5, 5, 75], ['lyd_0149', 4, 8, 8], ['lyd_0212', 3, 12, 15]]],
        ['硬拉日', [['lyd_0572', 3, 4, 4, 80], ['lyd_0487', 3, 8, 8], ['lyd_0404', 3, 10, 12]]],
        ['推举日', [['lyd_0251', 4, 6, 6, 72], ['lyd_0141', 4, 6, 8], ['lyd_0005', 3, 8, 10]]]] },
    // ---- two days a week ----
    { id: 'full-2x', name: '每周两练全身', level: '新手', goal: '综合', days: 2, minutes: 35, equip: '健身房', rest: 120,
      rules: { 'lyd_0569': 'double:2.5:3:10', 'lyd_0060': 'double:2.5:3:10', 'lyd_0575': 'double:2.5:3:10' },
      note: '时间少也能练全身：每周两次，中间隔两三天。两天都练到腿、推、拉。',
      plans: [
        ['两练 A', [['lyd_0569', 3, 6, 10], ['lyd_0060', 3, 6, 10], ['lyd_0128', 3, 8, 12], ['lyd_0212', 2, 12, 15], ['lyd_0401', 3, 30, 30]]],
        ['两练 B', [['lyd_0575', 3, 8, 10], ['lyd_0182', 3, 8, 12], ['lyd_0230', 3, 8, 12], ['lyd_0443', 3, 10, 12], ['lyd_0383', 2, 15, 20]]]] },
    { id: 'db-2x', name: '哑铃两练全身', level: '新手', goal: '综合', days: 2, minutes: 30, equip: '哑铃', rest: 90,
      note: '在家每周两次，一对哑铃加一张凳子。',
      plans: [
        ['哑铃两练 A', [['lyd_0514', 3, 10, 12], ['lyd_0038', 3, 8, 12], ['lyd_0105', 3, 10, 12], ['lyd_0212', 2, 12, 15], ['lyd_0409', 2, 10, 12]]],
        ['哑铃两练 B', [['lyd_0505', 3, 8, 12], ['lyd_0230', 3, 8, 12], ['lyd_0092', 3, 10, 12], ['lyd_0500', 2, 10, 12], ['lyd_0383', 2, 15, 20]]]] },
    { id: 'joint-machine', name: '关节友好 · 器械两练', level: '新手', goal: '综合', days: 2, minutes: 40, equip: '固定器械', rest: 90,
      note: '轨迹固定、没有跳跃，适合久坐、刚恢复训练或年纪较大时开始。最后用坡度走收尾。',
      plans: [
        ['器械两练 A', [['lyd_0443', 3, 12, 15], ['lyd_0044', 3, 10, 12], ['lyd_0128', 3, 10, 12], ['lyd_0608', 2, 12, 15], ['lyd_0426', 2, 10, 10]]],
        ['器械两练 B', [['lyd_0442', 3, 12, 15], ['lyd_0182', 3, 10, 12], ['lyd_0532', 2, 15, 20], ['lyd_0209', 2, 12, 15], ['lyd_1061', 1, 900, 900]]]] },
    // ---- glutes and legs ----
    { id: 'glute-gym', name: '臀腿塑形', level: '新手', goal: '增肌', days: 3, minutes: 35, equip: '健身房', rest: 90,
      note: '两次臀腿、一次上肢。以臀推、髋外展和单腿动作为主，适合想练臀腿线条的人。',
      plans: [
        ['臀腿 A', [['lyd_0577', 4, 8, 12], ['lyd_0443', 3, 10, 12], ['lyd_0575', 3, 8, 10], ['lyd_0532', 3, 15, 20], ['lyd_0600', 2, 12, 15]]],
        ['上肢与核心', [['lyd_0182', 3, 10, 12], ['lyd_0044', 3, 10, 12], ['lyd_0128', 3, 10, 12], ['lyd_0212', 3, 12, 15], ['lyd_0401', 3, 30, 30]]],
        ['臀腿 B', [['lyd_0487', 3, 8, 10], ['lyd_0518', 3, 10, 12], ['lyd_0442', 3, 10, 15], ['lyd_0501', 2, 10, 12], ['lyd_0597', 2, 15, 15]]]] },
    { id: 'glute-band', name: '居家臀腿 · 弹力带', level: '新手', goal: '增肌', days: 3, minutes: 25, equip: '弹力带', rest: 60,
      note: '一根环形弹力带、一根长弹力带即可。做到上限次数仍轻松时换更紧的弹力带。',
      plans: [
        ['弹力带臀腿 A', [['lyd_0853', 3, 15, 20], ['lyd_0860', 3, 15, 20], ['lyd_0858', 3, 12, 15], ['lyd_0862', 3, 15, 20], ['lyd_0847', 2, 15, 20]]],
        ['弹力带臀腿 B', [['lyd_0612', 3, 10, 12], ['lyd_0861', 3, 15, 20], ['lyd_0859', 3, 12, 15], ['lyd_0889', 3, 15, 20], ['lyd_0849', 2, 15, 20]]]] },
    // ---- small equipment ----
    { id: 'band-full', name: '弹力带全身', level: '新手', goal: '综合', days: 3, minutes: 25, equip: '弹力带', rest: 60,
      note: '出差或在家只有弹力带时的全身训练。A、B 交替。',
      plans: [
        ['弹力带 A', [['lyd_0853', 3, 15, 20], ['lyd_0662', 3, 8, 15], ['lyd_0687', 3, 12, 15], ['lyd_0740', 3, 10, 15], ['lyd_0786', 2, 10, 12]]],
        ['弹力带 B', [['lyd_0858', 3, 12, 15], ['lyd_0682', 3, 12, 15], ['lyd_0723', 3, 12, 15], ['lyd_0762', 2, 12, 15], ['lyd_0742', 2, 12, 15]]]] },
    { id: 'kb-full', name: '壶铃全身', level: '新手', goal: '综合', days: 3, minutes: 35, equip: '壶铃', rest: 90,
      note: '一到两只壶铃完成全身训练，摆荡练臀腿和心肺。A、B 交替。',
      plans: [
        ['壶铃 A', [['lyd_0844', 3, 10, 12], ['lyd_0655', 3, 8, 12], ['lyd_0672', 3, 10, 12], ['lyd_0834', 3, 15, 20], ['lyd_0401', 3, 30, 30]]],
        ['壶铃 B', [['lyd_0837', 3, 10, 12], ['lyd_0739', 3, 8, 10], ['lyd_0674', 3, 10, 12], ['lyd_0828', 2, 8, 10], ['lyd_0834', 3, 15, 20]]]] },
    // ---- fat loss: circuits, then steady cardio ----
    { id: 'fatloss-gym', name: '减脂循环 · 健身房', level: '新手', goal: '减脂', days: 3, minutes: 30, equip: '健身房', rest: 90,
      note: '前五个动作连成一轮，动作之间只休息 15 秒，每轮结束休息 90 秒，共三轮；最后用有氧收尾。配合饮食控制效果更好。',
      plans: [
        ['减脂循环 A', [['lyd_0514', 3, 12, 15], ['lyd_0025', 3, 10, 15], ['lyd_0105', 3, 12, 12], ['lyd_0834', 3, 15, 15], ['lyd_0959', 3, 20, 20], ['lyd_1035', 1, 600, 600]], { circuit: 5 }],
        ['减脂循环 B', [['lyd_0505', 3, 12, 12], ['lyd_0230', 3, 12, 12], ['lyd_0182', 3, 12, 12], ['lyd_0434', 3, 10, 12], ['lyd_0401', 3, 30, 30], ['lyd_1066', 1, 480, 480]], { circuit: 5 }]] },
    { id: 'hiit-bw', name: '徒手燃脂循环', level: '新手', goal: '减脂', days: 3, minutes: 25, equip: '徒手', rest: 60,
      note: '五个动作连成一轮，动作之间休息 15 秒，每轮结束休息 60 秒，共四轮。膝盖不适时把跳跃换成原地动作。',
      plans: [
        ['燃脂 A', [['lyd_0645', 4, 20, 30], ['lyd_0623', 4, 15, 20], ['lyd_0025', 4, 8, 15], ['lyd_0959', 4, 20, 30], ['lyd_0610', 4, 15, 20]], { circuit: 5 }],
        ['燃脂 B', [['lyd_1072', 4, 30, 30], ['lyd_0587', 4, 10, 15], ['lyd_0001', 4, 10, 15], ['lyd_0646', 4, 8, 12], ['lyd_0383', 4, 15, 20]], { circuit: 5 }]] },
    // ---- machines ----
    { id: 'machine-ppl', name: '器械推拉腿', level: '新手', goal: '增肌', days: 3, minutes: 35, equip: '固定器械', rest: 90,
      note: '全部用固定器械和绳索，推、拉、腿各一天，适合熟悉器械后想按部位练。',
      plans: [
        ['器械推', [['lyd_0044', 3, 10, 12], ['lyd_0008', 3, 10, 12], ['lyd_0074', 2, 12, 15], ['lyd_0047', 3, 10, 12], ['lyd_0334', 2, 12, 15]]],
        ['器械拉', [['lyd_0182', 3, 10, 12], ['lyd_0128', 3, 10, 12], ['lyd_0209', 3, 12, 15], ['lyd_0312', 3, 10, 12], ['lyd_0425', 3, 12, 15]]],
        ['器械腿', [['lyd_0443', 3, 10, 12], ['lyd_0515', 3, 10, 12], ['lyd_0442', 3, 10, 15], ['lyd_0608', 3, 12, 15], ['lyd_0529', 3, 12, 15]]]] },
    // ---- five and six days ----
    { id: 'bro-5', name: '五分化', level: '进阶', goal: '增肌', days: 5, minutes: 35, equip: '健身房', rest: 90,
      note: '胸、背、腿、肩、手臂各一天，每个部位每周一次、容量较高。',
      plans: [
        ['胸', [['lyd_0060', 4, 6, 10], ['lyd_0005', 3, 8, 12], ['lyd_0074', 3, 12, 15], ['lyd_0036', 3, 8, 12]]],
        ['背', [['lyd_0141', 4, 6, 10], ['lyd_0149', 3, 8, 10], ['lyd_0128', 3, 10, 12], ['lyd_0182', 3, 10, 12]]],
        ['腿', [['lyd_0569', 4, 6, 10], ['lyd_0443', 3, 10, 12], ['lyd_0575', 3, 8, 10], ['lyd_0442', 3, 10, 12], ['lyd_0529', 4, 12, 15]]],
        ['肩', [['lyd_0230', 4, 8, 12], ['lyd_0212', 4, 12, 15], ['lyd_0209', 3, 12, 15], ['lyd_0261', 3, 12, 15]]],
        ['手臂', [['lyd_0318', 3, 8, 12], ['lyd_0278', 3, 8, 12], ['lyd_0276', 3, 10, 12], ['lyd_0334', 3, 10, 12], ['lyd_0404', 3, 10, 15]]]] },
    { id: 'ulppl', name: '上下推拉腿五练', level: '进阶', goal: '增肌', days: 5, minutes: 35, equip: '健身房', rest: 120,
      note: '前两天上下肢偏重量，后三天推拉腿偏容量，每个部位每周练两次。',
      plans: [
        ['上肢', [['lyd_0060', 4, 5, 8], ['lyd_0149', 4, 6, 8], ['lyd_0251', 3, 6, 8], ['lyd_0141', 3, 6, 10]]],
        ['下肢', [['lyd_0569', 4, 5, 8], ['lyd_0575', 3, 6, 10], ['lyd_0443', 3, 10, 12], ['lyd_0529', 3, 12, 15]]],
        ['推', [['lyd_0005', 3, 8, 12], ['lyd_0044', 3, 10, 12], ['lyd_0212', 4, 12, 15], ['lyd_0334', 3, 10, 15]]],
        ['拉', [['lyd_0182', 3, 8, 12], ['lyd_0128', 3, 10, 12], ['lyd_0209', 3, 12, 15], ['lyd_0300', 3, 10, 12]]],
        ['腿', [['lyd_0561', 3, 6, 10], ['lyd_0442', 3, 10, 12], ['lyd_0487', 3, 8, 10], ['lyd_0608', 3, 12, 15]]]] },
    { id: 'ppl-6', name: '推拉腿六练', level: '进阶', goal: '增肌', days: 6, minutes: 40, equip: '健身房', rest: 120,
      note: '推拉腿一周两轮：第一轮偏重量，第二轮偏容量。恢复跟不上时改成每周五练顺延。',
      plans: [
        ['推 · 重', [['lyd_0060', 4, 5, 8], ['lyd_0251', 3, 6, 8], ['lyd_0005', 3, 8, 12], ['lyd_0212', 3, 12, 15], ['lyd_0334', 3, 10, 12]]],
        ['拉 · 重', [['lyd_0572', 3, 4, 6], ['lyd_0141', 3, 6, 10], ['lyd_0149', 3, 6, 10], ['lyd_0261', 3, 12, 15], ['lyd_0300', 3, 8, 12]]],
        ['腿 · 重', [['lyd_0569', 4, 5, 8], ['lyd_0575', 3, 8, 10], ['lyd_0443', 3, 10, 12], ['lyd_0442', 3, 10, 12], ['lyd_0529', 3, 12, 15]]],
        ['推 · 量', [['lyd_0038', 3, 8, 12], ['lyd_0004', 3, 8, 12], ['lyd_0074', 3, 12, 15], ['lyd_0212', 4, 12, 20], ['lyd_0280', 3, 10, 15]]],
        ['拉 · 量', [['lyd_0182', 3, 8, 12], ['lyd_0128', 3, 8, 12], ['lyd_0105', 3, 10, 12], ['lyd_0209', 3, 12, 15], ['lyd_0276', 3, 10, 12]]],
        ['腿 · 量', [['lyd_0561', 3, 6, 10], ['lyd_0515', 3, 8, 12], ['lyd_0487', 3, 8, 10], ['lyd_0608', 3, 12, 15], ['lyd_0577', 3, 8, 12]]]] },
    // ---- strength blocks ----
    { id: 'strength-3', name: '三练力量周期', level: '进阶', goal: '力量', days: 3, minutes: 35, equip: '杠铃', rest: 180, cycle: 'wave3',
      note: '主项按估算 1RM 的百分比定重量：一天大重量、一天中等、一天轻量多次。两周加重、一周减载，目标 RPE 随周变化。',
      plans: [
        ['重日', [['lyd_0569', 4, 5, 5, 78], ['lyd_0060', 4, 5, 5, 78], ['lyd_0149', 3, 6, 8]]],
        ['中日', [['lyd_0572', 3, 4, 4, 80], ['lyd_0251', 4, 5, 5, 72], ['lyd_0141', 3, 6, 8]]],
        ['轻日', [['lyd_0569', 3, 8, 8, 65], ['lyd_0060', 3, 8, 8, 65], ['lyd_0575', 3, 8, 10]]]] },
    { id: 'powerbuild-4', name: '力量增肌四练', level: '进阶', goal: '力量', days: 4, minutes: 55, equip: '健身房', rest: 150, cycle: 'rir5',
      rules: { 'lyd_0060': 'double:2.5:3:10', 'lyd_0569': 'double:2.5:3:10', 'lyd_0572': 'double:5:3:10' },
      note: '两天力量、两天增肌。五周里每周离力竭更近一点、组数逐步增加，第五周减载。',
      plans: [
        ['力量 · 上', [['lyd_0060', 4, 4, 6], ['lyd_0149', 4, 6, 8], ['lyd_0230', 3, 8, 10], ['lyd_0182', 3, 10, 12]]],
        ['力量 · 下', [['lyd_0569', 4, 4, 6], ['lyd_0575', 3, 6, 8], ['lyd_0443', 3, 10, 12], ['lyd_0404', 3, 10, 15]]],
        ['增肌 · 上', [['lyd_0005', 4, 8, 12], ['lyd_0128', 4, 10, 12], ['lyd_0212', 4, 12, 15], ['lyd_0278', 3, 10, 12], ['lyd_0300', 3, 10, 12]]],
        ['增肌 · 下', [['lyd_0572', 3, 5, 5], ['lyd_0487', 3, 8, 10], ['lyd_0442', 3, 10, 12], ['lyd_0608', 3, 12, 15], ['lyd_0529', 3, 12, 15]]]] },
  ];

  const FILTERS = {
    level: ['新手', '进阶'], goal: ['增肌', '力量', '综合', '减脂'], days: [2, 3, 4, 5, 6],
    equip: ['健身房', '杠铃', '哑铃', '固定器械', '壶铃', '弹力带', '徒手'],
  };
  /** Equipment kinds each home answer of the questionnaire can use. */
  const HOME = { 徒手: ['徒手'], 哑铃: ['哑铃', '徒手'], 壶铃: ['壶铃', '徒手'], 弹力带: ['弹力带', '徒手'] };

  /**
   * One plan of a program as a phone template. `resolve(key)` and `meta(ex)` come from the page.
   * Sets start with blank weight (the user's own history fills in later) and the rep range as the target.
   */
  function plan(program, index, resolve, meta) {
    const [name, moves, options] = program.plans[index];
    const circuit = options && options.circuit || 0;
    return { id: 0, name: (program.plans.length > 1 ? name : program.name).slice(0, 30), restSeconds: program.rest,
      moves: moves.map(([key, sets, min, max, pct], i) => {
        const x = resolve(key);
        if (!x || x.k !== key) throw Error('课表动作需更新 · ' + key);
        const m = meta(x), timed = /time/.test(m.log);
        const target = timed ? null : { min, max, effort: 0, ...(pct ? { pct } : {}) };
        const move = { key: x.k, name: x.n, ...m, sets: Array.from({ length: sets }, () => target ? [0, 0, min, 0, '', 0, '', target] : [0, 0, min, 0]) };
        // The first `circuit` moves run as one round: 15 s between moves, the plan's rest after the last one.
        if (i < circuit) { move.circuit = 'c1'; if (i < circuit - 1) move.rest = 15; }
        const rule = program.rules && program.rules[key];
        if (rule && !timed) move.rule = rule;
        return move;
      }) };
  }

  /**
   * Ranks programs for a short questionnaire: a = {days, minutes, level ('新手'|'有基础'|'进阶'), goal, place
   * ('gym'|'健身房'|'哑铃'|'壶铃'|'弹力带'|'徒手')}. missing(program) counts moves the current gym lacks (only used for 'gym');
   * minutesOf(program) is its longest day as the app estimates it (coach.js estimate); `minutes` holds the same
   * estimate rounded to 5 for when no page is there to work it out.
   * Returns [{program, score, reasons, trim}] best first; trim is true when the program runs longer than allowed.
   */
  function recommend(a, missing, minutesOf) {
    const long = pg => (minutesOf ? minutesOf(pg) : pg.minutes);
    const fitsPlace = pg => HOME[a.place] ? HOME[a.place].includes(pg.equip) : !['壶铃', '弹力带'].includes(pg.equip) || a.place === 'gym';
    return P.filter(fitsPlace).map(pg => {
      let score = 0;
      const reasons = [];
      if (a.level === '新手') score += pg.level === '新手' ? 3 : -3;
      else if (a.level === '进阶') score += pg.level === '进阶' ? 3 : -1;
      else score += pg.level === '进阶' ? 1 : 0.5;
      if (pg.level === a.level || (a.level === '有基础' && pg.level === '进阶')) reasons.push('适合' + (a.level === '有基础' ? '有基础' : a.level));
      if (pg.goal === a.goal) { score += 3; reasons.push('目标是' + a.goal); } else if (pg.goal === '综合' || a.goal === '综合') score += 1;
      const gap = Math.abs(pg.days - a.days);
      score -= gap;
      reasons.push(gap ? '每周 ' + pg.days + ' 练一轮；你每周 ' + a.days + ' 天，按完成顺序轮换即可' : '每周 ' + pg.days + ' 练');
      const minutes = long(pg), over = minutes - a.minutes;
      if (over > 0) { score -= over / 15; reasons.push('最长一天约 ' + minutes + ' 分钟，会按 ' + a.minutes + ' 分钟压缩辅助动作'); }
      else if (over < -30) score -= 0.5;
      if (a.place === 'gym') {
        const n = missing(pg);
        score += n ? -0.6 * n : 1;
        reasons.push(n ? '当前场地需替换 ' + n + ' 个动作，导入时自动换' : '当前场地可以直接练');
      } else if (a.place === '健身房' && ['健身房', '杠铃', '固定器械'].includes(pg.equip)) score += 1;
      else if (a.place !== '健身房' && pg.equip === a.place) score += 1;
      return { program: pg, score: Math.round(score * 10) / 10, reasons, trim: over > 0, minutes: Math.min(minutes, a.minutes) };
    }).sort((x, y) => y.score - x.score);
  }

  const api = { list: P, FILTERS, plan, recommend };
  root.LaiyingdePrograms = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
