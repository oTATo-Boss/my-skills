"""Regression tests for xhs-girl v5.2.0 hard gates: non-collapsing group draw, --brief anti-spoiler, --strict & --plan design card validation."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parent


class HardGateTests(unittest.TestCase):
    def test_group_draw_never_collapses_with_query_or_limit_and_brief_hides_spoilers(self):
        out = json.loads(subprocess.check_output([
            sys.executable, str(SCRIPTS / "draw_refs.py"),
            "--group", "--brief", "--query", "针织", "--vibe", "韩系", "--limit", "1", "--seed", "7",
        ], text=True))
        self.assertEqual(out["reference_status"], "ready")
        self.assertEqual(len(out["references"]), 8)
        self.assertEqual(len({r["id"] for r in out["references"]}), 8)
        for ref in out["references"]:
            self.assertNotIn("observations", ref)
            self.assertIn("inspection_mandate", ref)

    def test_plan_gate_rejects_under_drawn_refs_duplicate_hooks_unquoted_details_and_similar_prompts(self):
        p1 = (
            "3:4竖幅，朋友拿iPhone在桌对面近距略微俯拍，取景从头顶到大腿上段，图1保持她的五官、脸型、原肤色与长发，其余造型按本次设计。"
            "她微侧身斜靠深胡桃木椅背，左肩轻沉，一手轻勾燕麦白粗针织短开衫下摆，开衫只扣胸口中间两颗纽扣，"
            "上下自然微敞露出内搭炭灰细蕾丝抹胸边与一弯紧致腰侧曲线；下装穿水洗浅蓝低腰牛仔微喇裤，腰头斜搭细银腰链，"
            "与她左耳叠戴的银色耳骨夹、颈间细银锁骨链形成三点冷银呼应。她正说着话嘴唇微启带清透水光，眼下扫淡淡杏粉腮红，抬眼直视镜头。"
            "前景带出木桌沿与半杯冰美式玻璃杯，右侧大落地窗午后斜射自然光打亮面中与针织肌理，深木书架与米墙背景小底深景深清晰自然，不做单反虚化。"
        )
        p2 = (
            "3:4竖幅，夜晚露天清吧栏杆旁极近距离0.5x广角微俯拍，脸庞、锁骨与伸向前景的手占满视觉中心，图1保持她的五官、脸型、原肤色与长发。"
            "她侧坐金属高脚凳单腿伸展拉出修长腿线，穿黑色哑光罗纹斜肩短上衣配深灰毛呢百褶短裙，胸腰处拉出自然贴身微褶，叠戴黑色细丝绒choker与小银十字吊坠，"
            "指尖酒红猫眼美甲轻轻捏着滑落鼻梁一半的窄框黑墨镜。她微抬下颌从镜片上方斜睨直视镜头，琥珀美瞳映出闪光点，水润裸红唇微抿带俏皮反差。"
            "正面机顶强直闪直接打亮锁骨与冷白面部高光，将身后夜色街景与深色栏杆明显欠曝压暗落出清晰硬影，保留轻微高光晕染与细腻暗部颗粒。"
        )
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            f1, f2 = tmp_dir / "P01.txt", tmp_dir / "P02.txt"
            f1.write_text(p1, encoding="utf-8")
            f2.write_text(p2, encoding="utf-8")

            # 1) Bad plan: only 2 opened refs + duplicate hooks
            bad_plan = tmp_dir / "bad_plan.json"
            bad_plan.write_text(json.dumps({
                "candidates_opened": ["R01", "R02"],
                "hero_ref": "R01",
                "hero_soul": "太短",
                "support_refs": [],
                "vibe": "韩系甜辣",
                "palette_4layer": "深木底色×燕麦白主色×冷银点缀×暖窗光",
                "lighting_recipe": "日常 iPhone 原相机直出",
                "shots": [
                    {"id": "P01", "hook": "眼神直击", "framing_angle": "近距微俯拍", "quote_in_prompt": "不存在的原句摘录测试"},
                    {"id": "P02", "hook": "眼神直击", "framing_angle": "广角微俯拍", "quote_in_prompt": "正面机顶强直闪直接打亮锁骨"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            res_bad = subprocess.run(
                [sys.executable, str(SCRIPTS / "lint_prompt.py"), "--strict", "--plan", str(bad_plan), str(f1), str(f2)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(res_bad.returncode, 0)
            self.assertIn("candidates_opened", res_bad.stdout)
            self.assertIn("同组多钩子接力失败", res_bad.stdout)
            self.assertIn("未在提示词原文中兑现", res_bad.stdout)

            # 2) Valid plan passes cleanly
            good_plan = tmp_dir / "good_plan.json"
            good_plan.write_text(json.dumps({
                "candidates_opened": ["R01", "R04", "R12", "R109", "R217", "R406"],
                "hero_ref": "R406",
                "hero_soul": "近距斜侧俯拍配合开衫半扣不对称露肤与冷银配饰三点呼应的甜辣张力",
                "support_refs": [
                    {"id": "R217", "borrowed_micro_detail": "左耳银色耳骨夹与水润清透唇面近距精致高光"},
                    {"id": "R109", "borrowed_micro_detail": "P02侧坐高脚凳单腿伸展拉出腰臀折角与腿线延伸"},
                ],
                "vibe": "韩系甜辣",
                "palette_4layer": "深木或暗夜底色 × 燕麦白/黑主色 × 冷银耳骨夹与酒红美甲点缀 × 明确主光",
                "lighting_recipe": "原相机与直闪双张对照测试",
                "shots": [
                    {"id": "P01", "hook": "眼神直击与穿法失衡", "framing_angle": "近距略微俯拍半身", "quote_in_prompt": "开衫只扣胸口中间两颗纽扣"},
                    {"id": "P02", "hook": "直闪高反差与伸展腿线", "framing_angle": "0.5x广角微俯侧坐", "quote_in_prompt": "正面机顶强直闪直接打亮锁骨"},
                ],
            }, ensure_ascii=False), encoding="utf-8")
            res_ok = subprocess.run(
                [sys.executable, str(SCRIPTS / "lint_prompt.py"), "--strict", "--plan", str(good_plan), str(f1), str(f2)],
                capture_output=True, text=True,
            )
            # Legacy cards still satisfy the field checks but cannot authorize submission.
            self.assertEqual(res_ok.returncode, 1)
            failures = [line for line in res_ok.stdout.splitlines() if line.startswith("FAIL")]
            self.assertEqual(len(failures), 1, res_ok.stdout)
            self.assertIn("会话", failures[0])

            # 3) Near-duplicate P01/P02 prompts fail set diversity check
            f2_dup = tmp_dir / "P02_dup.txt"
            f2_dup.write_text(p1.replace("两颗纽扣", "一颗纽扣"), encoding="utf-8")
            good_plan_dup = tmp_dir / "good_plan_dup.json"
            plan_data = json.loads(good_plan.read_text(encoding="utf-8"))
            plan_data["shots"][1]["quote_in_prompt"] = "开衫只扣胸口中间一颗纽扣"
            good_plan_dup.write_text(json.dumps(plan_data, ensure_ascii=False), encoding="utf-8")
            res_dup = subprocess.run(
                [sys.executable, str(SCRIPTS / "lint_prompt.py"), "--strict", "--plan", str(good_plan_dup), str(f1), str(f2_dup)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(res_dup.returncode, 0)
            self.assertIn("高度雷同", res_dup.stdout)


if __name__ == "__main__":
    unittest.main()
