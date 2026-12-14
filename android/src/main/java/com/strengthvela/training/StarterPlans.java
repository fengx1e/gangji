package com.strengthvela.training;

import org.json.JSONArray;
import org.json.JSONObject;

/** Phone starter plans, in display order. Each call returns a fresh copy without database IDs. */
final class StarterPlans {
    private StarterPlans() {}

    static JSONArray create() {
        JSONArray plans = new JSONArray();
        plans.put(preset("推日分化 · 胸肩三头", 90,
                new String[]{"ex_0025", "ex_0314", "ex_0227", "ex_0405", "ex_0201"},
                new String[]{"杠铃卧推", "哑铃上斜卧推", "绳索站立飞鸟", "哑铃坐姿肩推", "绳索下压"},
                new int[]{450, 160, 125, 140, 200},
                new int[]{10, 10, 12, 10, 12}, 4));
        plans.put(preset("拉日分化 · 背部二头", 90,
                new String[]{"ex_2330", "ex_0027", "ex_0861", "ex_0292", "ex_0294"},
                new String[]{"绳索背阔肌全幅度下拉", "杠铃俯身划船", "绳索坐姿划船", "哑铃单臂俯身划船", "哑铃二头弯举"},
                new int[]{400, 450, 350, 180, 100},
                new int[]{10, 10, 12, 10, 12}, 4));
        plans.put(preset("腿部强化 · 下肢核心", 120,
                new String[]{"ex_0043", "ex_0085", "ex_0739", "ex_0585", "ex_0175"},
                new String[]{"杠铃全蹲", "杠铃罗马尼亚硬拉", "雪橇45度腿举", "固定器械腿伸展", "绳索跪姿卷腹"},
                new int[]{600, 550, 1000, 350, 225},
                new int[]{8, 10, 12, 15, 15}, 4));
        return plans;
    }

    private static JSONObject preset(String name, int rest, String[] keys, String[] names,
                                     int[] weights, int[] reps, int setsCount) {
        JSONArray moves = new JSONArray();
        for (int i = 0; i < keys.length; i++) {
            JSONArray sets = new JSONArray();
            for (int j = 0; j < setsCount; j++) sets.put(Workout.set(0, weights[i], reps[i], 0));
            moves.put(Workout.exercise(keys[i], names[i], sets));
        }
        return Wire.object("name", name, "restSeconds", rest, "moves", moves);
    }
}
