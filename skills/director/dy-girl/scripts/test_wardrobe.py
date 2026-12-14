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
    def session(self, mode="image", change=()):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        receipt = compiler.draw(folder, Namespace(
            retain=["D539", "D304", "D383", "D208", "D522", "D229"] if mode == "image" else [],
            mode=mode, change=change, anchor="D522", seed=111, avoid_recent=0, exclude=[], query="", vibe="", hook="", palette="",
        ))
        hero = "D304"
        self.assertNotIn("D227", [ref["id"] for ref in receipt["references"]])
        notes = {"hero_refs": [hero], "observations": {hero: "光线从左侧进入，让肩线和侧腰有明显的明暗层次。"},
                 "wardrobe": outfit()}
        if mode == "image":
            guide = (compiler.ROOT / "references/execution-core.md").read_text(encoding="utf-8")
            example = json.loads(guide.split("```json", 1)[1].split("```", 1)[0])
            notes = dict(example, wardrobe=outfit())
            notes["observations"]["D304"].update(
                seen="白色无袖翻领衬衫的前中扣线垂直落在腰头，腰侧有斜向细褶。",
                why="保留前中扣线的方向和腰侧的受力，不改变指定的酒红款。",
                keep=["前中扣线垂直", "腰侧有斜向细褶"])
            notes["wardrobe"]["seen"] = {
                "top": "深酒红鱼骨抹胸，杯面花卉刺绣，前中金色交叉扣，前中扣线垂直",
                "bottom": "同色短裙，裙摆叠着荷叶边，鞋在画外",
                "accessories": "细金项链落在领口",
                "wear": "滑肩长毛皮草堆在肘弯，金扣反光",
            }
            self.save(folder / "赏析.json", {
                rid: {k: item[k] for k in compiler.six_sources.READING}
                for rid, item in notes["observations"].items()})
            compiler.compose(folder)
        self.assertIn("wardrobe", compiler.read_json(folder / "观察.json"))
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
        self.assertEqual(plan["observations"], notes["observations"])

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
                keys = ["wear"] if mode == "局部调整" else ["top", "bottom", "wear", "accessories"]
                folder, notes = self.session(change=[[key, "重新设计整套服装" if not sources else "换黑色短外套"] for key in keys])
                notes["wardrobe"].update(mode=mode, sources=sources,
                    decision="以黑色短外套配白色翻领衬衫、细银项链和蓝色长裤",
                    keep=["黑色短外套", "白色翻领衬衫", "细银项链"] if not sources else
                         ["黑色短外套", "杯面花卉刺绣", "前中金色交叉扣"])
                target = dict(top="白色翻领衬衫", bottom="蓝色长裤", wear="黑色短外套", accessories="细银项链")
                notes["changes"] = {k: [notes["wardrobe"]["seen"][k], target[k]] for k in keys}
                self.save(folder / "观察.json", notes)
                compiler.unlock(folder)
                self.assertEqual(compiler.read_json(folder / "设计卡.json")["wardrobe"]["mode"], mode)

    def test_documented_example_and_in_draw_source(self):
        _, notes = self.session()
        guide = (compiler.ROOT / "references/execution-core.md").read_text(encoding="utf-8")
        example = json.loads(guide.split("```json", 1)[1].split("```", 1)[0])
        ids = list(notes["observations"])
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
                if not group[key]:
                    group[key] = "暗帘前侧身微转，肩上留下一道近光。"
        body["人物与妆发"]["妆面与发丝状态"] = "深色长直发垂在肩上"
        clothes = body["造型与材质对比"]
        first = next(iter(clothes))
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
        other["人物与妆发"]["妆面与发丝状态"] = "发束在领边分开，露出小金扣"
        other["姿态与神态"]["唇态与微情绪"] = "眼尾随着脸颊抬起，眉毛轻扬"
        self.save(folder / "设计卡.json", plan)
        compiler.compile_and_lint(folder, [], "9:16")
        text = (folder / "P02.md").read_text()
        self.assertNotIn("D227", text)
        self.assertNotIn(plan["wardrobe"]["decision"], text)
        plan.pop("wardrobe", None)
        self.save(folder / "设计卡.json", plan)
        with self.assertRaisesRegex(ValueError, "wardrobe"):
            compiler.compile_and_lint(folder, [], "9:16")

        # A missing receipt must not disable wardrobe checks.
        receipt = folder / ".reference-session" / "unlock.json"
        legacy = compiler.read_json(receipt)
        del legacy["wardrobe"]
        self.save(receipt, legacy)
        with self.assertRaisesRegex(ValueError, "reference"):
            compiler.compile_and_lint(folder, [], "9:16")


if __name__ == "__main__":
    unittest.main()
