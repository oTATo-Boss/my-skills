"""Behavioral checks for dy-girl: editorial filtering, tactile/color linting, and global history memory."""
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROLES = ["场景与环境", "服装", "妆造", "表情与眼神", "动作姿态与机位构图", "后期与滤镜"]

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

    def test_chinese_image_length_and_visual_details(self):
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
        for size in (321, 699, 700, 750, 800, 801):
            with self.subTest(size=size):
                text = rich_prompt + "光" * (size - self.lint.measure(rich_prompt)[1])
                self.assertEqual(self.lint.measure(text)[1], size)
                failures, warnings = self.lint.lint_image(text, strict=True)
                if 700 <= size <= 800:
                    self.assertEqual((failures, warnings), ([], []))
                else:
                    self.assertTrue(any("长度" in message for message in failures))


class DyGirlReferenceWorkflowTests(unittest.TestCase):
    def test_query_without_role_or_limit_never_collapses_to_one_ref_and_brief_hides_spoilers(self):
        out = json.loads(subprocess.check_output([
            sys.executable, str(SCRIPTS / "pick_refs.py"),
            "--query", "针织", "--brief", "--seed", "7",
        ], text=True))
        self.assertEqual(out["reference_status"], "ready")
        self.assertEqual(len(out["references"]), 6)
        self.assertEqual(len({r["id"] for r in out["references"]}), 6)
        self.assertEqual([r["role"] for r in out["references"]], ROLES)
        for ref in out["references"]:
            self.assertNotIn("styling", ref)
            self.assertIn("inspection_mandate", ref)

        vid = json.loads(subprocess.check_output([
            sys.executable, str(SCRIPTS / "pick_video_plan.py"),
            "--query", "镜", "--brief", "--seed", "7",
        ], text=True))
        self.assertEqual(len(vid["visual_reference_candidates"]["references"]), 6)

    def test_attach_library_rejected_even_after_rename(self):
        lint = load_module("lint_prompt")
        lib = next((SCRIPTS.parent / "assets/references").glob("*.jpg"))
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            renamed = folder / "renamed.jpg"
            renamed.write_bytes(lib.read_bytes())
            self.assertTrue(lint.check_attachments([lib]))
            self.assertTrue(lint.check_attachments([renamed]))
            self.assertTrue(lint.check_attachments([folder / "missing.jpg"]))
            self.assertEqual(lint.check_attachments([]), [])

    def test_plan_and_strict_gates_enforce_refs_hooks_quotes_and_diversity(self):
        p1 = (
            "9:16竖幅，图1保持她的五官、脸型、原肤色和黑长微卷发。暗调卧室玄关门旁近距高位前置微俯拍，持机手留画外，"
            "主体稳稳落在画面中上至中段避开右下角UI区。她穿酒红色细蕾丝拼接修身微V领针织短裙，"
            "两侧稳妥包裹支撑并自然托出锁骨窝与饱满事业线，针织在胸腰处拉出自然紧绷微褶；颈间戴细银链choker，"
            "一手轻撑胡桃木门框，另一手指尖做了酒红长美甲轻搭在领口边缘差一点停住。她微抬下巴垂眸直视镜头，"
            "眼神带戏谑掌控感、水润唇微张。单侧门缝透入冷白微光打亮冷白肩颈与锁骨皮脂高光，暗调房间背景大幅压暗保留门框轮廓，手机原相机高感微噪清晰自然。"
        )
        p2 = (
            "9:16竖幅，图1保持她的五官、脸型、原肤色和黑长微卷发。同一暗调玄关落地镜前对镜自拍，她微侧身半蹲切换重心顶出沙漏腰臀弧线，"
            "主体落在中段安全区避开右侧与底栏，右手稳握带立体小熊手机壳的手机在胸侧不挡整张脸。她穿同一套酒红细蕾丝修身微V领针织短裙，"
            "腿穿半透黑丝过膝袜，半透黑丝过膝袜袜口在大腿处留出极轻微的贴合勒肉弧度，左手带酒红美甲自然搭在大腿外侧。"
            "她偏头斜睨镜中镜头，单侧唇角极轻微勾起似笑非笑。门侧冷白微光勾勒出黑丝细腻反光与腰臀转折，压暗卧室床角退居暗影，保留真实肤质纹理与直出微颗粒。"
        )
        # Synthetic length padding isolates this test of the design card and distinct hooks.
        lint = load_module("lint_prompt")
        p1 += "窗" * (750 - lint.measure(p1)[1])
        p2 += "镜" * (750 - lint.measure(p2)[1])
        with tempfile.TemporaryDirectory() as tmp:
            tdir = Path(tmp)
            f1, f2 = tdir / "P01.txt", tdir / "P02.txt"
            f1.write_text(p1, encoding="utf-8")
            f2.write_text(p2, encoding="utf-8")

            bad_plan = tdir / "bad.json"
            bad_plan.write_text(json.dumps({
                "candidates_opened": ["D322"],
                "hero_ref": "D322",
                "hero_soul": "短",
                "support_refs": [],
                "alluring_intent": "短",
                "vibe": "御姐",
                "palette_4layer": "暗木×酒红×银链×冷白光",
                "lighting_recipe": "暗调门廊冷白微光",
                "shots": [
                    {"id": "P01", "hook": "破墙眼神", "framing_angle": "9:16俯拍", "quote_in_prompt": "不存在的句子摘录"},
                    {"id": "P02", "hook": "破墙眼神", "framing_angle": "9:16对镜", "quote_in_prompt": "半透黑丝过膝袜袜口"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            bad_res = subprocess.run(
                [sys.executable, str(SCRIPTS / "lint_prompt.py"), "--strict", "--plan", str(bad_plan), str(f1), str(f2)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(bad_res.returncode, 0)
            self.assertIn("candidates_opened", bad_res.stdout)
            self.assertIn("同组多钩子接力失败", bad_res.stdout)

            receipt = json.loads(subprocess.check_output([
                sys.executable, str(SCRIPTS / "pick_refs.py"), "--seed", "12", "--brief"
            ], text=True))
            opened = [r["id"] for r in receipt["references"]]
            draw = tdir / "draw.json"
            draw.write_text(json.dumps(receipt))
            quotes = ["单侧门缝透入冷白微光", "酒红色细蕾丝拼接修身微V领针织短裙", "颈间戴细银链choker",
                      "她微抬下巴垂眸直视镜头", "一手轻撑胡桃木门框", "手机原相机高感微噪清晰自然"]
            second_quotes = ["同一暗调玄关落地镜前", "酒红细蕾丝修身微V领针织短裙", "左手带酒红美甲",
                             "她偏头斜睨镜中镜头", "她微侧身半蹲", "真实肤质纹理与直出微颗粒"]
            good_plan = tdir / "good.json"
            good_plan.write_text(json.dumps({
                "candidates_opened": opened,
                "contributions": [
                    {"id": rid, "role": role, "observed": quote, "quote_in_prompt": {"P01": quote, "P02": second}}
                    for rid, role, quote, second in zip(opened, ROLES, quotes, second_quotes)
                ],
                "alluring_intent": "暗调私密玄关用酒红紧身针织留沟层次与黑丝袜口微压对比冷白肌肤，双视角制造破墙拿捏张力",
                "vibe": "暗调夜拍御姐",
                "palette_4layer": "深胡桃暗木压底 × 酒红主色 × 冷银choker与黑丝高光点缀 × 门侧冷白微光",
                "lighting_recipe": "暗调门廊 / 卧室冷白微光",
                "shots": [
                    {"id": "P01", "pose_camera": {"ref": opened[4], "pose_quote": quotes[4], "camera_quote": "近距高位前置微俯拍"}, "hook": "极高俯拍事业线与破墙眼神", "framing_angle": "9:16高位前置微俯拍避开右下UI", "quote_in_prompt": "两侧稳妥包裹支撑并自然托出锁骨窝与饱满事业线"},
                    {"id": "P02", "pose_camera": {"ref": opened[4], "pose_quote": "她微侧身半蹲", "camera_quote": "落地镜前对镜自拍"}, "hook": "对镜半蹲沙漏曲线与黑丝袜口", "framing_angle": "9:16对镜微侧半蹲居中上安全区", "quote_in_prompt": "半透黑丝过膝袜袜口在大腿处留出极轻微的贴合勒肉弧度"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            ok_res = subprocess.run(
                [sys.executable, str(SCRIPTS / "lint_prompt.py"), "--strict", "--draw", str(draw), "--plan", str(good_plan), str(f1), str(f2)],
                capture_output=True, text=True,
            )
            # Legacy cards still satisfy the field checks but cannot authorize submission.
            self.assertEqual(ok_res.returncode, 1)
            failures = [line for line in ok_res.stdout.splitlines() if line.startswith("FAIL")]
            self.assertEqual(len(failures), 1, ok_res.stdout)
            self.assertIn("会话", failures[0])

            plan = json.loads(good_plan.read_text())
            texts = [(str(f1), p1), (str(f2), p2)]
            lint = load_module("lint_prompt")
            from copy import deepcopy
            self.assertTrue(lint.validate_plan(good_plan, texts))
            for output in (receipt, {"visual_reference_candidates": receipt}):
                draw.write_text(json.dumps(output))
                self.assertEqual(lint.validate_plan(good_plan, texts, draw_path=draw), [])
            receipt["references"].reverse()
            draw.write_text(json.dumps(receipt))
            self.assertTrue(lint.validate_plan(good_plan, texts, draw_path=draw))
            receipt["references"].reverse()
            draw.write_text(json.dumps(receipt))
            for mistake in ("missing", "duplicate", "unused", "split", "two_sources", "old"):
                broken = deepcopy(plan)
                if mistake == "missing":
                    broken["contributions"].pop()
                elif mistake == "duplicate":
                    broken["contributions"][1]["id"] = opened[0]
                elif mistake == "unused":
                    broken["contributions"][1]["quote_in_prompt"] = "没有写进任何提示词的一句"
                elif mistake == "split":
                    broken["shots"][0]["pose_camera"]["ref"] = "D999"
                elif mistake == "two_sources":
                    broken["shots"][0]["pose_camera"]["camera_ref"] = opened[0]
                else:
                    del broken["contributions"]
                    broken.update(hero_ref=opened[0], support_refs=opened[1:3])
                bad_plan.write_text(json.dumps(broken, ensure_ascii=False))
                with self.subTest(mistake=mistake):
                    self.assertTrue(lint.validate_plan(bad_plan, texts, draw_path=draw))


if __name__ == "__main__":
    unittest.main()
