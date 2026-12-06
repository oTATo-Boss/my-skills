"""Behavioral checks for x-girl v7.0.0: editorial filtering, color/length linting, and global history memory."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent


def load_module(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class XGirlV7Tests(unittest.TestCase):
    def setUp(self):
        self.history = load_module("history_memory")
        self.lint = load_module("lint_prompt")

    def test_vocabulary_and_editorial_search_on_active_pool(self):
        for vocab in ("vibe", "hook", "palette"):
            data = json.loads(subprocess.check_output(
                [sys.executable, str(SCRIPTS / "reference_index.py"), "--vocabulary", vocab],
                text=True,
            ))
            self.assertGreaterEqual(len(data), 5, f"Expected broad {vocab} vocabulary")

        res = json.loads(subprocess.check_output(
            [sys.executable, str(SCRIPTS / "reference_index.py"), "--vibe", "日常表里反差", "--limit", "5"],
            text=True,
        ))
        self.assertEqual(res["reference_status"], "ready")
        self.assertGreater(res["count"], 0)
        for cand in res["candidates"]:
            self.assertEqual(cand["mode"], "露点")
            self.assertIn("editorial", cand)
            self.assertTrue(any("日常表里反差" in v for v in cand["editorial"]["vibe"]))

    def test_global_history_dedup_integrates_with_draw_and_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "history.json"
            self.history.record_entry(
                theme="深夜白床单反差四宫格",
                tier="发",
                vibes=["日推白嫩纯欲", "日常表里反差"],
                hooks=["极近贴脸压迫视角", "细带蕾丝与肌肤边界"],
                scene="室内",
                palette="白底暖红粉撞色系",
                lighting="高明度自然窗光清透直出",
                refs=["P102", "P103", "P104"],
                path=hist_path,
            )
            self.assertEqual(self.history.recent_excluded_refs(last=1, path=hist_path), ["P102", "P103", "P104"])

            draw_out = json.loads(subprocess.check_output([
                sys.executable, str(SCRIPTS / "draw_refs.py"),
                "--seed", "7", "--vibe", "日推白嫩", "--avoid-recent", "1",
                "--history", str(hist_path),
            ], text=True))
            self.assertEqual(draw_out["reference_status"], "ready")
            picked = {r["id"] for r in draw_out["references"]}
            self.assertTrue(picked.isdisjoint({"P102", "P103", "P104"}))
            self.assertEqual(draw_out["avoided_recent_refs"], ["P102", "P103", "P104"])
            self.assertTrue(all("editorial" in r for r in draw_out["references"]))

            idx_out = json.loads(subprocess.check_output([
                sys.executable, str(SCRIPTS / "reference_index.py"),
                "--facet", "scene=室内", "--avoid-recent", "1",
                "--history", str(hist_path), "--limit", "10",
            ], text=True))
            found = {c["id"] for c in idx_out["candidates"]}
            self.assertTrue(found.isdisjoint({"P102", "P103", "P104"}))

    def test_lint_prompt_supports_widened_length_and_color_order(self):
        rich_prompt = (
            "3:4竖幅，图1保持她的五官、脸型、原肤色和黑长直发。干净私密卧室床边极近距离前置俯拍，"
            "略微歪斜的手机随手构图带自然近距广角压迫感，视觉重心稳稳落在画面中段。"
            "她穿宽大白色棉质T恤下摆自然拉偏，露出酒红色细蕾丝边与细带在冷白肌肤上的锐利边界，"
            "腿穿油亮半透黑丝过膝袜，袜口在大腿处留出轻微贴合勒肉弧度，颈间细银链与锁骨碎发清楚可见。"
            "她一手撑在白床单褶皱上稳住重心，另一手轻拉衣摆，微微抬下巴直视镜头、眼神清醒带掌控感、唇面水润微张。"
            "右侧大窗高明度自然窗光直照面部、锁骨与床面，白床单受光边缘略微轻溢，身后浅灰窗帘与深木床头拉开清晰层次，"
            "保留真实手机直出肌理与自然血色，不做单反虚化。"
        )
        fails, warns = self.lint.lint(rich_prompt)
        self.assertEqual(fails, [])
        self.assertEqual(warns, [])

        # ~550+ chars should pass cleanly under widened 220-750 budget
        long_ok = rich_prompt + "黑丝表面在侧窗光下呈现细腻反光，酒红细带与浅灰窗帘背景形成鲜明色彩对比。" * 6
        fails2, warns2 = self.lint.lint(long_ok)
        self.assertEqual(fails2, [])
        self.assertFalse(any("长度" in w for w in warns2))


if __name__ == "__main__":
    unittest.main()
