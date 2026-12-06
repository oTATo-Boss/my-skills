"""Behavioral checks for dy-girl v3.0.0: editorial filtering, tactile/color linting, and global history memory."""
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


class DyGirlV3Tests(unittest.TestCase):
    def setUp(self):
        self.history = load_module("history_memory")
        self.lint = load_module("lint_prompt")

    def test_vocabulary_and_editorial_filtering(self):
        for vocab in ("vibe", "hook", "palette"):
            data = json.loads(subprocess.check_output(
                [sys.executable, str(SCRIPTS / "pick_refs.py"), "--vocabulary", vocab],
                text=True,
            ))
            self.assertGreaterEqual(len(data), 6, f"Expected broad {vocab} vocabulary")

        res = json.loads(subprocess.check_output(
            [sys.executable, str(SCRIPTS / "pick_refs.py"), "--vibe", "暗黑", "--role", "造型参考", "--limit", "3", "--seed", "7"],
            text=True,
        ))
        self.assertEqual(res["reference_status"], "ready")
        self.assertEqual(len(res["references"]), 3)
        for ref in res["references"]:
            self.assertIn("editorial", ref)
            self.assertTrue(any("暗黑" in v for v in ref["editorial"]["vibe"]))

    def test_global_history_dedup_works_for_image_and_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "history.json"
            self.history.record_entry(
                theme="暗调玄关黑丝对镜",
                media_type="image",
                vibes=["黑丝御姐诱惑"],
                hooks=["对镜自拍全身轮廓", "丝袜袜口与腿足质感"],
                scene="室内",
                palette="暗黑冷白高反差",
                lighting="暗调门廊冷白微光",
                refs=["D001", "D002", "D379"],
                path=hist_path,
            )
            self.history.record_entry(
                theme="床头暖灯微醺随手拍",
                media_type="video",
                vibes=["微醺卧室纯欲"],
                hooks=["极高俯拍锁骨与事业线"],
                scene="室内",
                palette="暗调酒红暖欲系",
                lighting="床头暖灯微醺私密感",
                video_rhythm="快甩反差型",
                refs=["D380", "D381"],
                path=hist_path,
            )

            self.assertEqual(self.history.recent_excluded_refs(last=1, path=hist_path), ["D380", "D381"])
            self.assertEqual(
                self.history.recent_excluded_refs(last=2, path=hist_path),
                ["D001", "D002", "D379", "D380", "D381"],
            )

            img_res = json.loads(subprocess.check_output([
                sys.executable, str(SCRIPTS / "pick_refs.py"),
                "--seed", "9", "--vibe", "暗黑", "--avoid-recent", "2",
                "--history", str(hist_path),
            ], text=True))
            self.assertEqual(img_res["reference_status"], "ready")
            picked = {r["id"] for r in img_res["references"]}
            self.assertTrue(picked.isdisjoint({"D001", "D002", "D379", "D380", "D381"}))
            self.assertEqual(img_res["avoided_recent_refs"], ["D001", "D002", "D379", "D380", "D381"])

            vid_res = json.loads(subprocess.check_output([
                sys.executable, str(SCRIPTS / "pick_video_plan.py"),
                "--seed", "9", "--vibe", "微醺", "--avoid-recent", "2",
                "--history", str(hist_path),
            ], text=True))
            vid_refs = {r["id"] for r in vid_res["visual_reference_candidates"]["references"]}
            self.assertTrue(vid_refs.isdisjoint({"D001", "D002", "D379", "D380", "D381"}))

    def test_lint_prompt_supports_widened_length_tactile_and_dark_recipes(self):
        rich_prompt = (
            "9:16竖幅，图1保持她的五官、脸型、原肤色和黑长微卷发。暗调卧室玄关落地镜前对镜自拍，"
            "她单手稳握带立体小熊手机壳的手机在胸侧不挡脸，身体微侧半蹲靠在门框旁，主体落在画面中上至中段避开右下角。"
            "她穿酒红色细蕾丝拼接修身一字肩短裙，两侧与下沿稳妥包裹支撑、领口自然留出锁骨与事业线，"
            "针织与蕾丝在腰臀处拉出自然紧绷微褶；腿穿半透黑丝过膝袜，袜口在大腿处留出极其轻微的贴合勒肉弧度，"
            "颈间戴细银链choker，另一只手做了酒红长美甲，指尖轻搭在裙摆外沿停住。"
            "她微抬下巴垂眸直视镜中镜头，眼神带一点戏谑掌控感、水润唇微张，几缕碎发贴在锁骨窝。"
            "单侧门缝透入冷白微光打亮冷白肩颈、锁骨皮脂高光与黑丝反光，暗调卧室背景压暗但保留镜框、床尾褶皱与高跟鞋轮廓，"
            "手机原相机高感微噪清晰自然，不做单反虚化。"
        )
        fails, warns = self.lint.lint_image(rich_prompt)
        self.assertEqual(fails, [])
        self.assertEqual(warns, [])

        # ~550+ chars should pass cleanly without length warn under widened 220-750 budget
        long_ok = rich_prompt + "房间一角微弱床头暖灯勾勒出镜边暗影层次，衣料褶皱与耳畔金属耳圈在微光下层次分明。" * 6
        fails2, warns2 = self.lint.lint_image(long_ok)
        self.assertEqual(fails2, [])
        self.assertFalse(any("长度" in w for w in warns2))


if __name__ == "__main__":
    unittest.main()
