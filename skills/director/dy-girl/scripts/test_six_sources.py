"""Offline image tests. One draw, six sources and several different photographs."""
from copy import deepcopy
import unittest

import compile_prompt as cp
import image_prompt as ip
import test_reference
import six_sources


class SixSources(unittest.TestCase):
    def setUp(self):
        self.case = test_reference.ReferenceTests()
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.folder = self.case.folder

    def test_draw_requests_all_six(self):
        result = cp.draw(self.folder, self.case.args)
        self.assertTrue(all(set(r) == {"id", "file"} for r in result["references"]))
        self.assertFalse((self.folder / "观察.json").exists())
        raw = cp.read_json(self.folder / "赏析.json")
        self.assertEqual(set(raw), {r["id"] for r in result["references"]})
        self.assertTrue(all(set(row) == {"seen", "detail", "why"} for row in raw.values()))

    def test_legacy_shortcut_cannot_unlock(self):
        cp.draw(self.folder, self.case.args)
        cp.write_json(self.folder / "观察.json", self.case.notes, overwrite=True)
        with self.assertRaisesRegex(ValueError, "赏析"):
            cp.unlock(self.folder)

    def test_replace_one_keeps_the_other_five(self):
        self.case.args.retain = ["D424", "D319", "D412", "D420", "D343"]
        self.case.args.anchor = None
        self.case.args.exclude = ["D522"]
        ids = {r["id"] for r in cp.draw(self.folder, self.case.args)["references"]}
        self.assertEqual(len(ids), 6)
        self.assertTrue(set(self.case.args.retain) < ids)
        self.assertNotIn("D522", ids)

    def test_analysis_before_choice(self):
        cp.draw(self.folder, self.case.args)
        data = self.case.readings()
        path = self.folder / "赏析.json"
        for key in ("detail", "why", "seen"):
            broken = deepcopy(data)
            broken["D522"][key] = ""
            cp.write_json(path, broken, overwrite=True)
            with self.assertRaisesRegex(ValueError, "D522"):
                cp.compose(self.folder)
            self.assertFalse((self.folder / "观察.json").exists())
        cp.write_json(path, data, overwrite=True)
        cp.compose(self.folder)
        notes = cp.read_json(self.folder / "观察.json")
        self.assertFalse(notes["wardrobe"]["sources"])
        self.assertFalse(notes["reference"]["source"])
        self.assertTrue(all(not row["role"] for row in notes["observations"].values()))

    def test_analysis_cannot_be_rewritten_to_fit(self):
        self.case.draw()
        self.case.notes["observations"]["D522"]["why"] = "直接替换原有的观察随意决定"
        cp.write_json(self.folder / "观察.json", self.case.notes, overwrite=True)
        with self.assertRaisesRegex(ValueError, "D522"):
            cp.unlock(self.folder)

    def test_fit_and_transfers_are_required(self):
        self.case.notes["fit"] = ""
        with self.assertRaisesRegex(ValueError, "组合"):
            self.case.unlock()

    def test_rejected_mix_never_creates_assignment(self):
        cp.draw(self.folder, self.case.args)
        cp.write_json(self.folder / "赏析.json", self.case.readings(), overwrite=True)
        result = cp.compose(self.folder, [("D383", "发丝贴肩的效果与当前画面冲突")])
        self.assertEqual(set(result["retain"]), set(self.case.args.retain) - {"D383"})
        self.assertEqual(result["exclude"], ["D383"])
        self.assertFalse((self.folder / "观察.json").exists())
        with self.assertRaisesRegex(ValueError, "取舍"):
            cp.compose(self.folder)

    def test_empty_transfer_blocks_unlock(self):
        self.case.notes["observations"]["D383"]["transfer"] = ""
        with self.assertRaisesRegex(ValueError, "D383"):
            self.case.unlock()

    def test_user_motion_anchor_cannot_be_reassigned(self):
        self.case.args.anchor = "D304"
        with self.assertRaisesRegex(ValueError, "指定机位"):
            self.case.unlock()

    def test_borrowed_why_is_rejected(self):
        cp.draw(self.folder, self.case.args)
        data = self.case.readings()
        data["D208"]["why"] = data["D304"]["why"]
        cp.write_json(self.folder / "赏析.json", data, overwrite=True)
        with self.assertRaisesRegex(ValueError, "重复"):
            cp.compose(self.folder)

    def test_missing_observation(self):
        self.case.notes["observations"].pop("D383", None)
        with self.assertRaisesRegex(ValueError, "六图"):
            self.case.unlock()

    def test_same_card_multiple_poses(self):
        plan = self.case.plan()
        for i, (pose, angle, gaze, lips) in enumerate([
            ("侧跪在沙发前，双膝相叠，重心在脚跟", "镜头随肩膀降低，近膝大远肩小",
             "上眼皮压低，视线越过手机落在镜面", "抬起一侧眉尾，脸颊略收，嘴唇微张"),
            ("蹲在椅边，双膝相叠，前脚掌压地", "顺着小臂向下俯视，肩近膝远",
             "视线落在下方的屏幕，眼尾弯起", "下眼睑跟着抬高，一侧嘴角刚抬起"),
        ], 2):
            shot = deepcopy(plan["shots"][0])
            shot.update(id=f"P{i:02}", derivation="保留交叠膝线，随重心调整手机高度和透视")
            body = shot["action_json"][ip.ROOT_KEY]
            body["姿态与神态"].update(承重支点与大轮廓=pose, 眼神落点与冷艳掌控=gaze, 唇态与微情绪=lips)
            body["拍摄与机位"]["视角与距离"] = angle
            if i == 3:
                body["拍摄与机位"].update(自拍方式与物理="前置自拍，手机位于右肩侧上方",
                                       景别与四边裁切="发顶切掉，近肩贴右侧边缘，下沿切到鞋")
                body["姿态与神态"]["持机手与空手动作"] = "右手持机出画，左手压在膝盖上"
            plan["shots"].append(shot)
        self.case.compile(plan)
        review = cp.read_json(self.folder / "验收.json")
        for key in ("P01", "P02", "P03"):
            self.assertEqual(set(review[key]["contributions"]), set(plan["observations"]))
            text = (self.folder / (key + ".md")).read_text()
            self.assertNotIn("D522", text)
            self.assertIn("黑色颈圈", text)
        self.assertIn("手机前置镜头", text)
        self.assertNotIn("后置镜头拍摄镜中倒影", text)
        body["人物与妆发"]["妆面与发丝状态"] = "整齐发髻，发丝拢在耳后"
        with self.assertRaisesRegex(ValueError, "P03.*D383"):
            self.case.compile(plan)

    def test_each_source_must_appear_in_its_own_fields(self):
        plan = self.case.plan()
        for rid, info in plan["observations"].items():
            with self.subTest(rid=rid):
                shot = deepcopy(plan["shots"][0])
                body = shot["action_json"][ip.ROOT_KEY]
                for key in six_sources.TARGETS[info["role"]]:
                    g, f = six_sources.PATHS[key]
                    for phrase in info["keep"]:
                        body[g][f] = body[g][f].replace(phrase, "遗漏原有细节")
                body["视觉核心意图"]["第一眼焦点"] = "，".join(info["keep"])
                with self.assertRaisesRegex(ValueError, "P01.*" + rid):
                    six_sources.check(shot, plan["observations"])

    def test_two_sources_can_contribute_distinct_lighting_and_space(self):
        item = self.case.notes["observations"]["D229"]
        item.update(role="场景与环境", transfer="只借地面亮部的暖色并放在左边受光处")
        self.case.notes["reference"]["light"] += "，亮处略偏暖"
        self.case.compile(self.case.plan())
        ledger = cp.read_json(self.folder / "验收.json")["P01"]["contributions"]
        self.assertIn("light", ledger["D229"]["fields"])
        self.assertIn("scene", ledger["D539"]["fields"])
        self.assertEqual(len(ledger), 6)

    def test_keywords_must_be_observed(self):
        self.case.notes["observations"]["D229"]["keep"][0] = "没有记录的灯光"
        with self.assertRaisesRegex(ValueError, "D229.*实见"):
            self.case.unlock()

    def test_ids_stay_out_of_prompt(self):
        plan = self.case.plan()
        plan["reference_rules"] = ["使用D304中的上衣和细节"]
        with self.assertRaisesRegex(ValueError, "P01.*编号"):
            self.case.compile(plan)

    def test_review_requires_six_individual_checks(self):
        self.case.compile(self.case.plan())
        p = self.folder / "验收.json"
        data = cp.read_json(p)
        data["P01"]["checks"].pop("D383")
        cp.write_json(p, data, overwrite=True)
        with self.assertRaisesRegex(ValueError, "P01.*六图"):
            cp.review(self.folder)

    def test_pose_alone_is_not_a_camera_plan(self):
        plan = self.case.plan()
        other = deepcopy(plan["shots"][0])
        other.update(id="P02", derivation="只改姿势名字，其他完全不改")
        other["action_json"][ip.ROOT_KEY]["姿态与神态"]["承重支点与大轮廓"] = "双膝相叠，侧跪在坐垫前"
        plan["shots"].append(other)
        with self.assertRaisesRegex(ValueError, "P02.*机位"):
            self.case.compile(plan)

    def test_no_copy_or_fake_evidence(self):
        plan = self.case.plan()
        plan["shots"].append(dict(deepcopy(plan["shots"][0]), id="P02"))
        with self.assertRaisesRegex(ValueError, "P02.*神态"):
            self.case.compile(plan)
        plan["observations"].clear()
        with self.assertRaisesRegex(ValueError, "observations"):
            self.case.compile(plan)


if __name__ == "__main__":
    unittest.main()
