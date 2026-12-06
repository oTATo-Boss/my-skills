"""Behavioral checks for editorial (vibe/hook/palette) filtering, color lint, and global history memory."""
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


class EditorialAndMemoryTests(unittest.TestCase):
    def setUp(self):
        self.ref_index = load_module("reference_index")
        self.draw_refs = load_module("draw_refs")
        self.history = load_module("history_memory")
        self.lint = load_module("lint_prompt")

    def test_editorial_vocabulary_and_search_on_real_library(self):
        for vocab in ("vibe", "hook", "palette"):
            out = subprocess.check_output(
                [sys.executable, str(SCRIPTS / "reference_index.py"), "--vocabulary", vocab],
                text=True,
            )
            data = json.loads(out)
            self.assertGreaterEqual(len(data), 6, f"Expected broad {vocab} vocabulary")

        out = subprocess.check_output(
            [sys.executable, str(SCRIPTS / "reference_index.py"), "--vibe", "清冷", "--hook", "眼神", "--limit", "5"],
            text=True,
        )
        res = json.loads(out)
        self.assertEqual(res["reference_status"], "ready")
        self.assertGreater(res["count"], 0)
        for cand in res["candidates"]:
            self.assertIn("editorial", cand)
            self.assertTrue(any("清冷" in v for v in cand["editorial"]["vibe"]))
            self.assertTrue(any("眼神" in h for h in cand["editorial"]["hook"]))

    def test_validate_visual_enforces_editorial_when_required(self):
        row = {
            "id": "R01",
            "title": "测试",
            "file": "assets/R01.jpg",
            "visual": {
                "schema_version": 1,
                "facets": {
                    k: {"tags": [k], "observation": "可见观察", "evidence": "observed"}
                    for k in self.ref_index.FACETS
                },
                "transferable_mechanism": "机制",
                "limitations": ["无"],
                "review": {"date": "2026-12-06", "method": "visual-inspection", "image_sha256": "a" * 64},
            },
        }
        self.assertEqual(self.ref_index.validate_visual(row, require_editorial=False), [])
        self.assertTrue(self.ref_index.validate_visual(row, require_editorial=True))

        row["visual"]["editorial"] = {
            "vibe": ["清冷疏离"],
            "hook": ["眼神直击与情绪瞬间"],
            "palette_family": "中性冷灰系",
        }
        self.assertEqual(self.ref_index.validate_visual(row, require_editorial=True), [])

        bad = json.loads(json.dumps(row))
        bad["visual"]["editorial"]["vibe"] = []
        self.assertTrue(self.ref_index.validate_visual(bad, require_editorial=True))

    def test_global_history_memory_and_avoid_recent_integration(self):
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "history.json"
            self.history.record_entry(
                theme="窗边松弛日常",
                vibes=["韩系时髦", "松弛日常"],
                hooks=["眼神直击与情绪瞬间", "腰胯比例曲线", "手势贴脸与指尖细节"],
                scene="室内",
                palette="暖米奶油系",
                refs=["R01", "R02", "R03"],
                shots=["隔桌对拍", "手势贴脸"],
                path=hist_path,
            )
            self.history.record_entry(
                theme="暗夜直闪辣妹",
                vibes=["暗夜辣妹"],
                hooks=["直闪与明暗高反差"],
                scene="室外",
                palette="暗调高反差",
                refs=["R04", "R05"],
                shots=["直闪夜拍"],
                path=hist_path,
            )

            self.assertEqual(self.history.recent_excluded_refs(last=1, path=hist_path), ["R04", "R05"])
            self.assertEqual(
                self.history.recent_excluded_refs(last=2, path=hist_path),
                ["R01", "R02", "R03", "R04", "R05"],
            )

            draw_out = json.loads(subprocess.check_output([
                sys.executable, str(SCRIPTS / "draw_refs.py"),
                "--seed", "11", "--vibe", "清冷", "--avoid-recent", "2",
                "--history", str(hist_path),
            ], text=True))
            self.assertEqual(draw_out["reference_status"], "ready")
            picked_ids = {r["id"] for r in draw_out["references"]}
            self.assertTrue(picked_ids.isdisjoint({"R01", "R02", "R03", "R04", "R05"}))
            self.assertEqual(draw_out["avoided_recent_refs"], ["R01", "R02", "R03", "R04", "R05"])
            self.assertTrue(all("editorial" in r for r in draw_out["references"]))

            idx_out = json.loads(subprocess.check_output([
                sys.executable, str(SCRIPTS / "reference_index.py"),
                "--facet", "scene=室外", "--avoid-recent", "2",
                "--history", str(hist_path), "--limit", "10",
            ], text=True))
            found_ids = {c["id"] for c in idx_out["candidates"]}
            self.assertTrue(found_ids.isdisjoint({"R01", "R02", "R03", "R04", "R05"}))

    def test_lint_prompt_color_order_warning(self):
        flat = (
            "朋友拿手机近距离平拍，景深清晰背景可辨，右侧窗光照亮侧脸，她抬眼直视镜头，"
            "身穿针织外套配牛仔裤，一手整理头发，靠在墙边桌旁，画面自然有轻微噪点。"
        )
        _, warns = self.lint.lint(flat)
        self.assertTrue(any("色彩秩序提醒" in w for w in warns))

        colorful = (
            "朋友拿手机近距离斜侧拍，手机小底深景深背景清晰可辨，右侧自然窗光照亮侧脸与浅米白针织开衫，"
            "内搭炭灰罗纹吊带与水洗牛仔裤，耳畔银色小耳环提亮，背后是深木色书柜与白墙留白，"
            "她抬眼直视镜头，一手轻拨耳侧发丝并端起玻璃杯，画面自然有轻微直出颗粒。"
        )
        _, warns2 = self.lint.lint(colorful)
        self.assertFalse(any("色彩秩序提醒" in w for w in warns2))


if __name__ == "__main__":
    unittest.main()
