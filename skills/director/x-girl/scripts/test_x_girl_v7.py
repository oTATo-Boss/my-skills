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


class XGirlV71HardGateTests(unittest.TestCase):
    def test_group_draw_never_collapses_hides_spoilers_and_rotates_tier_and_vibe(self):
        history = load_module("history_memory")
        with tempfile.TemporaryDirectory() as tmp:
            hist_path = Path(tmp) / "history.json"
            history.record_entry(
                theme="旧测试",
                tier="发",
                vibes=["日常表里反差"],
                hooks=["极近贴脸压迫视角"],
                scene="室内",
                palette="私密室内自然对比系",
                lighting="高明度自然窗光清透直出",
                refs=["P024", "P056"],
                path=hist_path,
            )
            out = json.loads(subprocess.check_output([
                sys.executable, str(SCRIPTS / "draw_refs.py"),
                "--group", "--brief", "--query", "丝袜", "--limit", "1",
                "--avoid-recent", "2", "--history", str(hist_path), "--seed", "7",
            ], text=True))
            self.assertEqual(out["reference_status"], "ready")
            self.assertEqual(len(out["references"]), 8)
            self.assertEqual(len({r["id"] for r in out["references"]}), 8)
            self.assertEqual(out["suggested_tiers"], ["卖", "要"])
            self.assertIn("日常表里反差", out["recent_vibes_to_rotate"])
            for ref in out["references"]:
                self.assertNotIn("observations", ref)
                self.assertIn("inspection_mandate", ref)

    def test_plan_and_strict_gates_enforce_refs_tier_hooks_quotes_and_diversity(self):
        p1 = (
            "3:4竖幅，干净私密卧室落地镜前贴地极低机位广角微仰拍，图1保持她的五官、脸型、冷白嫩滑肤色与黑长直发。"
            "她屈膝坐在白色长毛地毯上，单手撑地毯稳住微微后仰重心，另一手拿手机半遮脸只露挑起的掌控眼神；"
            "身穿黑色细蕾丝交叉绑带设计款套装，另一手指尖轻勾细带主动递出胸前曲线，下身配白色薄丝大腿袜，"
            "白色薄丝大腿袜袜口在冷白大腿处压出轻微贴合弧度，一腿伸向镜头前景占去右侧画面产生近距微透视压迫。"
            "右侧大窗高明度自然窗光直照冷白肌肤与薄丝光泽，米白纱帘与长毛地毯拉开清晰明度边界，保留真实手机直出肌理。"
        )
        p2 = (
            "3:4竖幅，同一卧室床沿半米内极近距离前置高俯拍，持机手留画外，略微歪斜的手机随手构图带近距微透视压迫，图1保持她的五官、脸型、冷白嫩滑肤色与黑长直发。"
            "她半躺斜靠素色亚麻靠枕，左肘撑在微皱白床单上稳住身体，右手指尖轻拉黑色细蕾丝绑带边缘主动递出曲线，颈间细银链与几缕锁骨碎发紧贴冷白肌肤。"
            "她微微抬下巴直视近距手机镜头，眼神清醒直白带掌控感、水润红唇微启。右侧高明度自然窗光切亮锁骨窝、肩头皮脂微光与黑色蕾丝锐利边界，"
            "白床单受光边缘带极其轻微的高光轻溢，深灰床头暗部托出立体层次，真实手机清透直出画质不做单反虚化。"
        )
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            f1, f2 = tdir / "P01.txt", tdir / "P02.txt"
            f1.write_text(p1, encoding="utf-8")
            f2.write_text(p2, encoding="utf-8")

            active_ids = [
                r["id"] for r in json.loads((SCRIPTS.parent / "assets/references/manifest.json").read_text())
                if r.get("mode") == "露点"
            ]
            opened = active_ids[:6]

            bad_plan = tdir / "bad.json"
            bad_plan.write_text(json.dumps({
                "candidates_opened": opened[:2],
                "hero_ref": opened[0],
                "hero_soul": "短",
                "support_refs": [],
                "tier": "无效档",
                "vibe": "日推白嫩纯欲",
                "palette_4layer": "白毯×黑蕾丝×银链×窗光",
                "lighting_recipe": "高明度自然窗光清透直出",
                "shots": [
                    {"id": "P01", "hook": "重复钩子", "framing_angle": "低位仰拍", "quote_in_prompt": "不存在的原句"},
                    {"id": "P02", "hook": "重复钩子", "framing_angle": "极近俯拍", "quote_in_prompt": "右手指尖轻拉黑色细蕾丝绑带边缘"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            bad_res = subprocess.run(
                [sys.executable, str(SCRIPTS / "lint_prompt.py"), "--strict", "--plan", str(bad_plan), str(f1), str(f2)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(bad_res.returncode, 0)
            self.assertIn("candidates_opened", bad_res.stdout)
            self.assertIn("tier", bad_res.stdout)
            self.assertIn("同组多钩子接力失败", bad_res.stdout)

            good_plan = tdir / "good.json"
            good_plan.write_text(json.dumps({
                "candidates_opened": opened,
                "hero_ref": opened[0],
                "hero_soul": "贴地极低机位立镜广角仰拍配合前景白丝长腿占满右侧画幅，高明度侧窗光衬出冷白肌肤与黑蕾丝锐利边界",
                "support_refs": [
                    {"id": opened[1], "borrowed_micro_detail": "黑色细蕾丝绑带与细银链在冷白胸腰肌肤上的明度边界与轻压弧度"},
                    {"id": opened[2], "borrowed_micro_detail": "P02半米内床沿极近高俯拍单肘撑床主动提拉细带的进行时动机"},
                ],
                "tier": "卖",
                "vibe": "日推白嫩纯欲 + 镜面纵深自拍",
                "palette_4layer": "白长毛地毯与白床单底色 × 黑色细蕾丝绑带与薄白丝主色 × 细银链与水润红唇点缀 × 右侧高明度自然窗光",
                "lighting_recipe": "高明度自然窗光清透直出",
                "shots": [
                    {"id": "P01", "hook": "对镜低位长腿压迫与挡脸掌控", "framing_angle": "3:4贴地低机位立镜广角微仰拍", "quote_in_prompt": "白色薄丝大腿袜袜口在冷白大腿处压出轻微贴合弧度"},
                    {"id": "P02", "hook": "半米内极近俯视与细带蕾丝边界", "framing_angle": "3:4床沿半米内前置高俯拍", "quote_in_prompt": "右手指尖轻拉黑色细蕾丝绑带边缘"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            ok_res = subprocess.run(
                [sys.executable, str(SCRIPTS / "lint_prompt.py"), "--strict", "--plan", str(good_plan), str(f1), str(f2)],
                capture_output=True, text=True,
            )
            # Legacy cards still satisfy the field checks but cannot authorize submission.
            self.assertEqual(ok_res.returncode, 1)
            failures = [line for line in ok_res.stdout.splitlines() if line.startswith("FAIL")]
            self.assertEqual(len(failures), 1, ok_res.stdout)
            self.assertIn("会话", failures[0])
