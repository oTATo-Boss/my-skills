"""Exercise wardrobe decisions without generating media or updating history."""
import json
import tempfile
import unittest
from argparse import Namespace
from copy import deepcopy
from pathlib import Path

import compile_prompt as compiler


def outfit():
    return {
        "mode": "原款",
        "sources": ["指定:D227"],
        "seen": "深酒红鱼骨抹胸的杯面花卉刺绣延续到腰侧，前中金色交叉扣与滑肩长毛皮草形成疏密对比。",
        "decision": "沿用整套配色与工艺，背面看不清，不虚构系带。",
        "keep": ["深酒红鱼骨抹胸", "杯面花卉刺绣", "前中金色交叉扣", "滑肩长毛皮草"],
    }


class WardrobeTests(unittest.TestCase):
    def session(self, mode="image"):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        receipt = compiler.draw(folder, Namespace(
            mode=mode, seed=18, avoid_recent=0, exclude=["D227"], query="", vibe="", hook="", palette="",
        ))
        self.assertIn("wardrobe", compiler.read_json(folder / "观察.json"))
        hero = receipt["references"][0]["id"]
        self.assertNotIn("D227", [ref["id"] for ref in receipt["references"]])
        notes = {"hero_refs": [hero], "observations": {hero: "光线从左侧进入，让肩线和侧腰有明显的明暗层次。"},
                 "wardrobe": outfit()}
        self.save(folder / "观察.json", notes)
        return folder, notes

    @staticmethod
    def save(path, data):
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_specified_outfit_is_independent_of_hero(self):
        folder, notes = self.session()
        compiler.unlock(folder)
        plan = compiler.read_json(folder / "设计卡.json")
        self.assertEqual(plan.get("wardrobe"), notes["wardrobe"])
        self.assertEqual(plan["hero_refs"], notes["hero_refs"])

    def test_reject_missing_or_unsupported_observation(self):
        for value in (None, dict(outfit(), sources=["D227"]), dict(outfit(), sources=["指定:D99999"]),
                      dict(outfit(), keep=["午夜蓝丝绒裙", "杯面花卉刺绣", "滑肩长毛皮草"]),
                      dict(outfit(), keep=["杯面花卉刺绣"] * 3)):
            with self.subTest(value=value):
                folder, notes = self.session()
                self.save(folder / "观察.json", dict(notes, wardrobe=value))
                with self.assertRaisesRegex(ValueError, "wardrobe"):
                    compiler.unlock(folder)

    def test_design_and_authorized_change(self):
        for mode, sources in (("自主设计", []), ("局部调整", ["指定:D227"])):
            with self.subTest(mode=mode):
                folder, notes = self.session()
                notes["wardrobe"].update(mode=mode, sources=sources,
                    decision="改用黑色短外套，保留杯面花卉刺绣和前中金色交叉扣，透出袖口层次。",
                    keep=["黑色短外套", "杯面花卉刺绣", "前中金色交叉扣"])
                self.save(folder / "观察.json", notes)
                compiler.unlock(folder)
                self.assertEqual(compiler.read_json(folder / "设计卡.json")["wardrobe"]["mode"], mode)

    def test_documented_example_and_in_draw_source(self):
        _, notes = self.session()
        guide = (compiler.ROOT / "references/execution-core.md").read_text(encoding="utf-8")
        example = json.loads(guide.split("```json", 1)[1].split("```", 1)[0])
        ids = notes["hero_refs"]
        card = example["wardrobe"]
        for source in ("指定:D227", ids[0], "用户:服装附件一"):
            compiler.validate_wardrobe(dict(card, sources=[source]), ids, compiler.library())

    def test_video_wear_and_final_text(self):
        folder, _ = self.session("video")
        compiler.unlock(folder)
        plan = compiler.read_json(folder / "设计卡.json")
        plan["alluring_intent"] = "保留金扣与红色刺绣的光泽差异"
        shot = plan["shots"][0]
        shot["hook"] = "手臂轻抬带动毛袖"
        shot["slots"].update(opening="夜间室内手机随手拍，人物靠近一面窄镜。",
            pose="起身时左肩略侧向镜面，左手一直留在腰侧。",
            wear="深酒红鱼骨抹胸，杯面花卉刺绣，前中金色交叉扣，滑肩长毛皮草。",
            styling="耳后松挽低髻，保持自然碎发。",
            expression="目光从屏幕落到镜里的扣子上。",
            light="一束近光沿袖口扫过，在金扣上留下细小反光。",
            background="身后暗帘始终保持安静。")
        for drift in (False, True):
            if drift:
                shot["slots"]["wear"] = "午夜蓝丝绒裙搭配珍珠耳钉。"
            shot["video_prompt"] = "【视频梗概】对镜随手拍【参考素材】仅人物【内容】0–4秒" + "".join(shot["slots"].values()) + "4–8秒毛袖落回肘弯，画面停在镜中。"
            self.save(folder / "设计卡.json", plan)
            if drift:
                with self.assertRaisesRegex(ValueError, "V01.*深酒红"):
                    compiler.compile_and_lint(folder, [], "9:16")
            else:
                compiler.compile_and_lint(folder, [], "9:16")
                self.assertNotIn("D227", (folder / "V01.txt").read_text())

    def test_second_image_cannot_swap_fabric_or_edit_lock(self):
        folder, _ = self.session()
        compiler.unlock(folder)
        plan = compiler.read_json(folder / "设计卡.json")
        plan.update(alluring_intent="金色交叉扣与红色刺绣", shooting_mode="对镜自拍", profile_prompt="成年女性，深酒红自然卷发")
        shot = plan["shots"][0]
        shot["hook"] = "金扣与皮草对比"
        body = shot["action_json"]["抖音手机人像动作卡"]
        for group in body.values():
            for key in group:
                group[key] = "暗帘前侧身微转，肩上留下一道近光。"
        body["拍摄与机位"]["自拍方式与物理"] = "右手对镜自拍，手机避开眼睛"
        clothes = body["造型与材质对比"]
        first = next(iter(clothes))
        clothes[first] = "深酒红鱼骨抹胸，杯面花卉刺绣，前中金色交叉扣，滑肩长毛皮草"
        second = deepcopy(shot)
        second["id"] = "P02"
        plan["shots"].append(second)
        other = second["action_json"]["抖音手机人像动作卡"]
        other["造型与材质对比"][first] = "午夜蓝丝绒裙和珍珠细链"
        other["人物与妆发"]["妆面与发丝状态"] = clothes[first]
        self.save(folder / "设计卡.json", plan)
        with self.assertRaisesRegex(ValueError, "P02.*深酒红"):
            compiler.compile_and_lint(folder, [], "9:16")
        self.assertFalse((folder / "P01.md").exists())
        other["造型与材质对比"][first] = clothes[first]
        self.save(folder / "设计卡.json", plan)
        compiler.compile_and_lint(folder, [], "9:16")
        text = (folder / "P02.md").read_text()
        self.assertNotIn("D227", text)
        self.assertNotIn(plan["wardrobe"]["decision"], text)
        plan.pop("wardrobe", None)
        self.save(folder / "设计卡.json", plan)
        with self.assertRaisesRegex(ValueError, "wardrobe"):
            compiler.compile_and_lint(folder, [], "9:16")

        # Existing v11.0 receipts and cards did not store this field.
        receipt = folder / ".reference-session" / "unlock.json"
        legacy = compiler.read_json(receipt)
        del legacy["wardrobe"]
        self.save(receipt, legacy)
        compiler.compile_and_lint(folder, [], "9:16")


if __name__ == "__main__":
    unittest.main()
