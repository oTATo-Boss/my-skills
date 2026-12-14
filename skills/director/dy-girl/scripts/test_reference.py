"""Reference fidelity regressions. Uses local data only, no generation or history writes."""
import json
import tempfile
import unittest
from argparse import Namespace
from copy import deepcopy
from pathlib import Path

import compile_prompt as compiler
import image_prompt


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.args = Namespace(mode="image", anchor=None, seed=111, avoid_recent=0, exclude=[],
                              query="", vibe="", hook="", palette="", change=[])
        guide = (compiler.ROOT / "references/execution-core.md").read_text(encoding="utf-8")
        self.notes = json.loads(guide.split("```json", 1)[1].split("```", 1)[0])

        self.args.retain = list(self.notes["observations"])
        self.original = deepcopy(self.notes["observations"])

    def readings(self):
        return {rid: {k: item[k] for k in compiler.six_sources.READING}
                for rid, item in self.original.items()}

    def draw(self):
        compiler.draw(self.folder, self.args)
        compiler.write_json(self.folder / "赏析.json", self.readings(), overwrite=True)
        compiler.compose(self.folder)
        compiler.write_json(self.folder / "观察.json", self.notes, overwrite=True)

    def unlock(self):
        self.draw()
        compiler.unlock(self.folder)
        return compiler.read_json(self.folder / "设计卡.json")

    def plan(self):
        plan = self.unlock()
        plan.update(alluring_intent="下垂的眼神与竖直的扣线", profile_prompt="成年女性，深棕长发半扎")
        shot = plan["shots"][0]
        shot["hook"] = "浅色沙发上交膝垂眼"
        for group in shot["action_json"][image_prompt.ROOT_KEY].values():
            for key in group:
                if not group[key]:
                    group[key] = "眼镜映出侧面暖光，发丝落在脸侧"
        body = shot["action_json"][image_prompt.ROOT_KEY]
        body["人物与妆发"]["妆面与发丝状态"] = "深色长直发沿着肩侧落下，发束在领边分开"
        body["姿态与神态"]["唇态与微情绪"] = "手机挡住唇线，眼睑稍垂，眉心放松"
        return plan

    def compile(self, plan):
        compiler.write_json(self.folder / "设计卡.json", plan, overwrite=True)
        return compiler.compile_and_lint(self.folder, [], "9:16")

    def test_old_unbound_notes_do_not_unlock(self):
        del self.notes["reference"]
        w = self.notes["wardrobe"]
        w.update(mode="局部调整", seen="；".join(w["seen"].values()), decision="改露腰短衫、低腰牛仔短裤和一条细腰链")
        with self.assertRaisesRegex(ValueError, "reference|授权|wardrobe"):
            self.unlock()

    def test_manifest_excludes_invented_camera(self):
        self.notes["reference"]["camera"] = "前置自拍，在额头斜上方举机"
        with self.assertRaisesRegex(ValueError, "D522.*对镜"):
            self.unlock()

    def test_disallow_unrequested_restyle(self):
        self.notes["wardrobe"]["mode"] = "局部调整"
        with self.assertRaisesRegex(ValueError, "授权"):
            self.unlock()

    def test_reject_contradiction_before_lock(self):
        self.notes["reference"]["angle"] = "前置手机从额头上方大俯拍"
        with self.assertRaisesRegex(ValueError, "对镜"):
            self.unlock()

    def test_waistline_in_source_record(self):
        self.notes["wardrobe"]["seen"]["top"] = "白色无袖翻领衬衫，下摆露腰"
        with self.assertRaisesRegex(ValueError, "高腰"):
            self.unlock()

    def test_output_review_requires_an_actual_decision(self):
        plan = self.plan()
        self.compile(plan)
        path = self.folder / "验收.json"
        review = compiler.read_json(path)
        row = review["P01"]
        self.assertEqual(row["reference"], "D522")
        self.assertEqual(row["status"], "待看图")
        with self.assertRaisesRegex(ValueError, "P01"):
            compiler.review(self.folder)
        from PIL import Image
        image = self.folder / "test.png"
        Image.new("RGB", (288, 512), "gray").save(image)
        row["checks"] = dict(D539="米棕地毯铺到脚下", D304="白衬衣与猫耳相符", D383="长直发从领边分开",
                             D208="目光向下压低", D522="交膝坐在靠垫前", D229="暗发软边保留")
        row.update(image=str(image), status="偏离", camera="手机位置偏高，比例不符",
                   pose="手臂落点正确，低头看屏幕", wardrobe="衣摆变成露腰短版",
                   light="暗墙被打亮，阴影丢失")
        compiler.write_json(path, review, overwrite=True)
        self.assertFalse(compiler.review(self.folder)["ok"])
        row.update(status="通过", camera="镜中腰腹高度，站至大腿", wardrobe="白衫扎入高腰裤，颈圈腿环都在",
                   light="右侧衣领亮，头发并入暗墙")
        compiler.write_json(path, review, overwrite=True)
        self.assertTrue(compiler.review(self.folder)["ok"])
        (self.folder / "P01.md").write_text("后改的文稿")
        with self.assertRaisesRegex(ValueError, "P01"):
            compiler.review(self.folder)

    def test_missing_source_accessories_before_unlock(self):
        self.notes["wardrobe"]["seen"]["accessories"] = "黑色颈圈和细金属框眼镜"
        with self.assertRaisesRegex(ValueError, "发饰"):
            self.unlock()

    def test_cannot_sneak_waist_chain_into_free_field(self):
        plan = self.plan()
        body = plan["shots"][0]["action_json"][image_prompt.ROOT_KEY]
        body["视觉核心意图"]["第一眼焦点"] = "露腰短衫下一条银色腰链"
        with self.assertRaisesRegex(ValueError, "P01.*腰链"):
            self.compile(plan)

    def test_gaze_is_governed_by_expression_source(self):
        self.notes["observations"]["D304"]["role"] = "动作姿态与机位构图"
        self.notes["observations"]["D522"]["role"] = "服装"
        self.notes["wardrobe"]["sources"] = ["指定:D304"]
        self.notes["reference"].update(source="D304", gaze="上眼皮压低，看向镜中自己的眼睛")
        self.unlock()

    def test_missing_expression_evidence_cannot_hide_behind_camera(self):
        self.notes["reference"]["gaze"] = "瞪大眼睛直视镜头"
        with self.assertRaisesRegex(ValueError, "D208.*表情"):
            self.compile(self.plan())

    def test_different_method_and_unbound_legacy_are_blocked(self):
        plan = self.plan()
        plan["shooting_mode"] = "前置自拍"
        with self.assertRaisesRegex(ValueError, "shooting_mode"):
            self.compile(plan)
        receipt = self.folder / ".reference-session" / "unlock.json"
        data = compiler.read_json(receipt)
        del data["reference"]
        compiler.write_json(receipt, data, overwrite=True)
        with self.assertRaisesRegex(ValueError, "旧图片"):
            self.compile(plan)

    def test_binding_and_all_shots(self):
        plan = self.plan()
        self.assertEqual(plan["shooting_mode"], "对镜自拍")
        second = deepcopy(plan["shots"][0])
        second["id"] = "P02"
        plan["shots"].append(second)
        second["action_json"][image_prompt.ROOT_KEY]["姿态与神态"]["唇态与微情绪"] = "眉尾略提起，眼尾随脸颊收紧"
        for group, fields in second["action_json"][image_prompt.ROOT_KEY].items():
            for name, original in fields.items():
                if name not in {n for _, n in compiler.reference_lock.FIELDS.values()}:
                    continue
                with self.subTest(field=name):
                    fields[name] = original + "，改成举高俯拍或另加腰链"
                    with self.assertRaisesRegex(ValueError, "P02"):
                        self.compile(plan)
                    self.assertFalse((self.folder / "P01.md").exists())
                    fields[name] = original
        self.compile(plan)
        text = (self.folder / "P02.md").read_text()
        self.assertIn("单侧宽腿环与黑色过膝袜", text)
        self.assertNotIn("D304", text)
        self.assertNotIn("D522", text)
        plan["reference"]["source"] = "D303"
        with self.assertRaisesRegex(ValueError, "reference"):
            self.compile(plan)

    def test_only_authorized_detail_changes(self):
        self.args.change = [["accessories", "猫耳改成银发夹"]]
        self.notes["changes"] = {"accessories": ["黑色猫耳发饰", "银发夹"]}
        self.notes["wardrobe"].update(mode="局部调整", decision="只将黑色猫耳发饰换成银发夹")
        self.compile(self.plan())
        text = (self.folder / "P01.md").read_text()
        self.assertIn("银发夹、黑色颈圈和细金属框眼镜", text)
        self.assertNotIn("猫耳", text)

    def test_change_cannot_expand_scope(self):
        self.args.change = [["accessories", "猫耳改成银发夹"]]
        self.notes["changes"] = {"bottom": ["黑色贴身高腰短裤", "低腰牛仔短裤"]}
        self.notes["wardrobe"]["mode"] = "局部调整"
        with self.assertRaisesRegex(ValueError, "授权"):
            self.unlock()


if __name__ == "__main__":
    unittest.main()
