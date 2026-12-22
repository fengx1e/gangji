"""Synthetic tests for the offline converter. Run with python -I scripts/test_exercise_backup.py."""
import copy
import runpy
import unittest
from pathlib import Path

convert = runpy.run_path(str(Path(__file__).with_name("convert-exercise-backup.py")))["convert"]
catalog = {"exercises": [{"k": "lyd_0001", "n": "测试动作"}]}


class ConversionTest(unittest.TestCase):
    def test_references_and_same_names(self):
        short, long = "cx_01234567", "cx_" + "a" * 32
        row = {"key": short, "name": "甲", "sets": [[1, 200, 8, 1]], "alternate": long}
        data = {"format": "laiyingde-backup", "version": 2,
                "history": [{"kept": [row], "moves": [], "notes": {long: "备注"}}],
                "templates": [{"moves": [row]}],
                "personal": {"customExercises": [{"k": key, "n": "同名"} for key in (short, long)],
                             "notes": {short: "保留"}, "exercisePrefs": {long: {"load": "one"}},
                             "trainingSettings": {"favorites": [short], "excluded": [long],
                                                  "rack_home": {"machines": {short: 7}}}}}
        original = copy.deepcopy(data)
        result = convert(data, {}, catalog)
        self.assertEqual(original, data)
        self.assertEqual(convert(result, {}, catalog), result)
        self.assertEqual(result["app"]["exerciseIds"], 2)
        p = result["personal"]
        a, b = (e["k"] for e in p["customExercises"])
        self.assertRegex(a, r"^lyd_c_[0-9a-f]{32}$")
        self.assertEqual(b, "lyd_c_" + "a" * 32)
        self.assertNotEqual(a, b)
        expected = dict(row, key=a, name="同名", alternate=b)
        self.assertEqual(result["history"][0]["kept"], [expected])
        self.assertEqual(result["templates"][0]["moves"], [expected])
        self.assertEqual(result["history"][0]["notes"], {b: "备注"})
        self.assertEqual(p["notes"], {a: "保留"})
        self.assertEqual(p["exercisePrefs"], {b: {"load": "one"}})
        self.assertEqual(p["trainingSettings"], {"favorites": [a], "excluded": [b],
                                               "rack_home": {"machines": {a: 7}}})

    def test_both_settings_and_history_notes_are_converted(self):
        old, new = "ex_0025", "lyd_0001"
        data = {"format": "laiyingde-backup", "version": 2, "app": {"exerciseIds": 2},
                "history": [{"moves": [], "notes": {old: "ex_0025"}}],
                "personal": {"trainingSettings": {"rack_default": {"machines": {old: 1}}},
                             "tools": {"rack_home": {"machines": {old: 2}}, "favorites": [old]}}}
        with self.assertRaises(ValueError):
            convert(data, {}, catalog)
        result = convert(data, {"ids": {old: new}}, catalog)
        self.assertEqual(result["history"][0]["notes"], {new: "ex_0025"})
        self.assertEqual(result["personal"]["trainingSettings"]["rack_default"]["machines"], {new: 1})
        self.assertEqual(result["personal"]["tools"]["rack_home"]["machines"], {new: 2})
        self.assertEqual(result["personal"]["tools"]["favorites"], [new])
        self.assertEqual(convert(result, {}, catalog), result)

    def test_no_implicit_merge(self):
        data = {"format": "laiyingde-backup", "version": 1, "personal": {
            "customExercises": [{"k": prefix + "a" * 32} for prefix in ("cx_", "lyd_c_")]}}
        with self.assertRaises(ValueError):
            convert(data, {}, catalog)


if __name__ == "__main__":
    unittest.main()
