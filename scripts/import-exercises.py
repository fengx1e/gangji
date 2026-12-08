import json
import os
import shutil
import sys
from pathlib import Path

PART_MAP = {
    'chest': '胸部',
    'back': '背部',
    'upper legs': '下肢',
    'lower legs': '下肢',
    'shoulders': '肩部',
    'neck': '肩部',
    'upper arms': '手臂',
    'lower arms': '手臂',
    'waist': '核心',
    'cardio': '有氧',
}

EQUIP_MAP = {
    'barbell': '杠铃',
    'ez barbell': '杠铃',
    'olympic barbell': '杠铃',
    'trap bar': '杠铃',
    'dumbbell': '哑铃',
    'cable': '绳索',
    'rope': '绳索',
    'leverage machine': '固定器械',
    'smith machine': '固定器械',
    'sled machine': '固定器械',
    'assisted': '固定器械',
    'upper body ergometer': '固定器械',
    'skierg machine': '固定器械',
    'stationary bike': '固定器械',
    'elliptical machine': '固定器械',
    'stepmill machine': '固定器械',
    'body weight': '自重',
    'weighted': '自重',
}

TARGET_MAP = {
    'pectorals': '胸大肌',
    'lats': '背阔肌',
    'upper back': '上背部',
    'traps': '斜方肌',
    'spine': '竖脊肌',
    'delts': '三角肌',
    'biceps': '肱二头肌',
    'triceps': '肱三头肌',
    'forearms': '前臂肌群',
    'quads': '股四头肌',
    'hamstrings': '腘绳肌',
    'glutes': '臀大肌',
    'calves': '小腿肌群',
    'adductors': '大腿内收肌',
    'abductors': '臀中肌/外展',
    'abs': '腹直肌',
    'serratus anterior': '前锯肌',
    'levator scapulae': '肩胛提肌',
    'cardiovascular system': '心肺耐力',
}

# Dataset muscle names -> body-map regions (react-native-body-highlighter slugs, see THIRD_PARTY_NOTICES).
# Names that have no region on the body map (hip flexors, ankles, feet, hands, cardio) are left out.
MUSCLE_SLUG = {
    'pectorals': 'chest', 'chest': 'chest', 'upper chest': 'chest',
    'lats': 'upper-back', 'latissimus dorsi': 'upper-back', 'upper back': 'upper-back',
    'rhomboids': 'upper-back', 'back': 'upper-back',
    'traps': 'trapezius', 'trapezius': 'trapezius', 'levator scapulae': 'trapezius',
    'spine': 'lower-back', 'lower back': 'lower-back',
    'delts': 'deltoids', 'deltoids': 'deltoids', 'shoulders': 'deltoids',
    'rear deltoids': 'deltoids', 'rotator cuff': 'deltoids',
    'biceps': 'biceps', 'brachialis': 'biceps', 'triceps': 'triceps',
    'forearms': 'forearm', 'wrists': 'forearm', 'wrist flexors': 'forearm',
    'wrist extensors': 'forearm', 'grip muscles': 'forearm',
    'quads': 'quadriceps', 'quadriceps': 'quadriceps', 'hamstrings': 'hamstring',
    'glutes': 'gluteal', 'abductors': 'gluteal',
    'adductors': 'adductors', 'groin': 'adductors', 'inner thighs': 'adductors',
    'calves': 'calves', 'soleus': 'calves', 'shins': 'tibialis',
    'abs': 'abs', 'core': 'abs', 'abdominals': 'abs', 'lower abs': 'abs',
    'obliques': 'obliques', 'serratus anterior': 'obliques',
    'sternocleidomastoid': 'neck',
}
# The dataset files knee-dominant lifts under glutes and gives leg extensions a hamstring helper.
KNEE_DOMINANT = ('squat', 'leg press', 'lunge', 'step-up', 'step up', 'split squat', 'hack')


def muscles(item, part):
    """Share of each body-map region per completed set: 1 for the target, 0.5 for helpers."""
    if part == '有氧':
        return {}
    name = (item.get('name') or '').lower()
    target = MUSCLE_SLUG.get((item.get('target') or '').lower())
    found = {}
    if target == 'gluteal' and any(word in name for word in KNEE_DOMINANT):
        found = {'quadriceps': 1, 'gluteal': 0.75}
    elif target:
        found[target] = 1
    if 'leg extension' in name:
        return found
    for muscle in item.get('secondary_muscles') or []:
        slug = MUSCLE_SLUG.get(muscle.lower())
        if slug and slug not in found:
            found[slug] = 0.5
    return found


DEFAULT_WEIGHT_BY_EQUIP = {
    '杠铃': 400,
    '哑铃': 120,
    '绳索': 200,
    '固定器械': 350,
    '自重': 0,
    '其他': 100,
}

DEFAULT_REPS_BY_EQUIP = {
    '杠铃': 10,
    '哑铃': 10,
    '绳索': 12,
    '固定器械': 12,
    '自重': 15,
    '其他': 12,
}

# Boost most-used gym staples to top of each equipment section for instant access
POPULAR_IDS = [
    '0025', '0047', '0314', '0289', '0227', '0577', '0662',
    '0027', '0292', '2330', '0198', '0861', '0652', '0017',
    '0043', '0085', '0336', '0739', '0585', '0586',
    '0405', '0334', '0178', '0215', '0091',
    '0294', '0031', '0201', '0200', '0241',
    '0175', '0274', '0472', '0464',
]
POPULAR_RANK = {eid: idx for idx, eid in enumerate(POPULAR_IDS)}


def main():
    if len(sys.argv) < 3:
        print('Usage: python import-exercises.py <dataset_dir> <assets_dir>')
        sys.exit(1)

    dataset_dir = Path(sys.argv[1])
    assets_dir = Path(sys.argv[2])
    json_path = dataset_dir / 'data' / 'exercises.json'
    media_dir = assets_dir / 'media'

    with open(json_path, 'r', encoding='utf-8') as f:
        raw = json.load(f)

    # Public copies of the dataset lack name_zh; keep the Chinese names already in catalog.js.
    known_names = {}
    previous_js = assets_dir / 'catalog.js'
    if previous_js.is_file():
        for line in previous_js.read_text(encoding='utf-8').splitlines():
            if line.startswith('window.EXERCISE_LIST='):
                known_names = {entry['k']: entry['n'] for entry in json.loads(line[len('window.EXERCISE_LIST='):].rstrip(';'))}

    if media_dir.exists():
        shutil.rmtree(media_dir)
    media_dir.mkdir(parents=True, exist_ok=True)

    catalog = []
    copied = 0
    missing_gif = 0
    by_exact_name = {}

    for item in raw:
        eid = str(item['id']).strip()
        key = f'ex_{eid}'
        name_zh = (item.get('name_zh') or known_names.get(key) or item.get('name') or '').strip()
        name_en = (item.get('name') or '').strip()
        by_exact_name[name_en.lower()] = (key, name_zh)

        part = PART_MAP.get((item.get('body_part') or '').lower(), '核心')
        equip_raw = (item.get('equipment') or '').lower()
        equip = EQUIP_MAP.get(equip_raw, '其他')
        target = TARGET_MAP.get((item.get('target') or '').lower(), item.get('target') or part)

        gif_rel = item.get('gif_url') or ''
        src_gif = dataset_dir / gif_rel
        dst_gif_name = f'{eid}.gif'
        dst_gif = media_dir / dst_gif_name
        if src_gif.is_file():
            shutil.copy2(src_gif, dst_gif)
            copied += 1
        else:
            missing_gif += 1
            dst_gif_name = ''

        steps_zh = (item.get('instruction_steps') or {}).get('zh') or []
        if not steps_zh:
            inst_zh = (item.get('instructions') or {}).get('zh') or ''
            if inst_zh:
                steps_zh = [inst_zh]

        catalog.append({
            'k': key,
            'n': name_zh,
            'en': name_en,
            'p': part,
            'e': equip,
            't': target,
            'm': muscles(item, part),
            'f': f'media/{dst_gif_name}' if dst_gif_name else '',
            'w': DEFAULT_WEIGHT_BY_EQUIP.get(equip, 100),
            'r': DEFAULT_REPS_BY_EQUIP.get(equip, 12),
            's': steps_zh,
            'pop': POPULAR_RANK.get(eid, 9999),
        })

    # Sort so popular staple lifts appear first within each part/equipment group
    catalog.sort(key=lambda x: (x['pop'], x['k']))
    for item in catalog:
        item.pop('pop', None)

    legacy_map = {
        'bench': 'ex_0025',
        'incline': 'ex_0314',
        'shoulder': 'ex_0405',
        'squat': 'ex_0043',
        'lunge': 'ex_0336',
        'crunch': 'ex_0274',
        'core': 'ex_0175',
        'pull': 'ex_2330',
        'row': 'ex_0292',
        'curl': 'ex_0294',
        'pushup': by_exact_name.get('push-up', ('ex_0662', ''))[0],
    }

    out_js = assets_dir / 'catalog.js'
    payload = (
        'window.EXERCISE_ATTRIBUTION="© Gym visual — https://gymvisual.com/";\n'
        'window.LEGACY_EXERCISE_KEYS=' + json.dumps(legacy_map, ensure_ascii=False, separators=(',', ':')) + ';\n'
        'window.EXERCISE_LIST=' + json.dumps(catalog, ensure_ascii=False, separators=(',', ':')) + ';\n'
    )
    out_js.write_text(payload, encoding='utf-8')

    print(f'Imported {len(catalog)} exercises, copied {copied} GIFs, missing {missing_gif}.')
    print(f'catalog.js size: {out_js.stat().st_size / 1024:.1f} KB')
    for check in ['push-up', 'dumbbell lateral raise', 'pull-up', 'barbell squat', 'barbell full squat', 'cable pulldown', 'cable standing fly', 'cable pushdown', 'cable seated row', 'cable kneeling crunch', 'crunch floor']:
        if check in by_exact_name:
            print('EXACT:', check, '->', by_exact_name[check])


if __name__ == '__main__':
    main()
