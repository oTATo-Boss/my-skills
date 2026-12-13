"""Offline image delivery contracts. Scene descriptions are synthetic test data."""

from copy import deepcopy
import hashlib
import json
from types import SimpleNamespace
from pathlib import Path
import tempfile
import unittest

import compile_prompt as cli

ROOT = "全链路视觉逆向工程配置"
OBS = [
    (
        "光从木窗右上方照进来，窗格在木椅上投下窄影",
        "明暗交界把人从墙边分出来",
        "窗框留在右侧",
        "窗棂投影压在椅背",
    ),
    (
        "浅灰针织开衫只扣中间两颗，手肘把袖管挤起",
        "肘弯把软面料压成斜纹",
        "保留袖管挽起的松量",
        "袖口挽起堆出斜褶",
    ),
    ("银色发夹靠近发际线，耳坠接住下方的反光", "两点亮银引向眼尾", "用侧光挑出发夹", "银发夹映出一线亮光"),
    ("下巴略收，眼睑轻抬，眼神落向镜头近侧", "眼神早于转头抵达", "让嘴角慢半拍", "上眼睑刚抬起一半"),
    (
        "她斜坐木椅左手撑住扶手，镜头在右前方稍高",
        "承重的手与肩线构成斜线",
        "保持俯拍和左手支撑",
        "左手撑住木椅扶手",
    ),
    ("阴影里有细颗粒，针织线圈在亮部依然分明", "暗部保留木纹层次", "压住高光不过曝", "暗部留细小颗粒"),
]


def option(axis, text, contrast):
    looks = {
        "姿态": ("斜领针织露出一侧肩线", "侧腰收进立体褶裥", "重心换到前腿同时转肩", "眼尾带笑却抿住唇", "门外硬光切过近肩"),
        "交流": ("削肩短背心露出整段手臂", "背部线条与直发分开", "手臂架到镜框上沿", "侧眼越过镜面看过来", "侧窗光擦过下颌"),
    }
    keys = ("剪裁", "身形", "动作", "神态", "氛围")
    chosen = ("浅灰针织开衫内叠白棉衬衫", "细罗纹针织贴住上臂", "左手撑住木椅扶手",
              "双唇轻合，一侧嘴角刚向上提", "右侧偏上透入柔和窗光")
    return dict(侧重=axis, 方案=text, 同框依据=contrast, 否决项=[], **dict(zip(keys, looks.get(axis, chosen), strict=True)))


def image_plan(folder, version=8):
    receipt = cli.draw(
        folder,
        SimpleNamespace(
            version=version,  # default to the frozen v8 compatibility fixture
            mode="image",
            engine="standard",
            seed=87,
            avoid_recent=0,
            exclude=[],
            query="",
            vibe=[],
            hook=[],
            palette="",
        ),
    )
    notes = folder / "观察.json"
    rows = cli.read(notes)
    for key, values in zip(rows["observations"], OBS, strict=True):
        rows["observations"][key] = dict(zip(("可见事实", "视觉作用", "迁移设计", "验收特征"), values))
        rows["observations"][key].update(关键关系="若删去就失去" + values[1], 适配取舍="保留局部关系，按这张重构" + values[2])
    notes.write_text(json.dumps(rows))
    cli.unlock(folder)
    plan = cli.read(folder / "设计卡.json")
    plan.update(
        vibe="安静的侧脸带一点挑衅",
        palette_4layer="木棕、浅灰、银色与暖白窗光",
        lighting_recipe="右侧窗光",
        alluring_intent="回头时让视线先越过肩线落在镜头旁",
        shooting_mode="他拍",
    )
    shot = plan["shots"][0]
    assert "slots" not in shot
    shot.update(hook="肩线未转眼神先到", framing_angle="右前方俯拍半身", quote_in_prompt=OBS[0][-1])
    shot["pose_camera"].update(pose_quote=OBS[4][-1], camera_quote="右前方轻微俯拍")
    for row, obs in zip(plan["contributions"], OBS, strict=True):
        row["quote_in_prompt"] = obs[-1]
    example = cli.read(cli.ROOT / "scripts/fixtures/window.json")
    assert shot["action_json"] == cli.read(cli.ROOT / "templates/mode_template.json")
    shot["action_json"] = example
    plan["brief"] = dict(方向="定向", 角色取舍="保留用户要求的长袖和肩线", 候选=[option("定向", "坐姿回眸", "回望和背身同时可见")], 选择理由="侧向机位可以同时看见肩线与眼睛")
    shot["direction"] = dict(造型图=plan["candidates_opened"][1], 表现图=plan["candidates_opened"][3], 主导图=plan["candidates_opened"][4], 预期="正装的距离感", 反差="身体背向镜头而眼神主动回应", 表达="克制地接住对方的目光", 保留关系="撑住扶手，肩先停而眼睛回转")
    shot["review"] = dict(造型原句=OBS[1][-1], 表现原句=OBS[3][-1], 构图原句="右前方轻微俯拍", 去掉后损失="若头肩同时转正就看不出姿态差", 判定="通过")
    shot["direction"].update(造型落点=OBS[1][-1], 姿态落点=OBS[4][-1], 表现落点=OBS[3][-1], 机位落点="右前方轻微俯拍")
    shot["retention"] = {row["id"]: "保留了原图中的" + row["observed"]["视觉作用"]
                         for row in plan["contributions"]}
    shot["review"].update(造型原句="浅灰针织开衫内叠白棉衬衫", 轮廓原句="硬挺棉领从柔软前襟里翻出来", 否决项=[])
    plan["brief"]["用户限定"] = "用户指定长袖叠穿白衬衫"
    shot["画面变化"] = {}
    body = example[ROOT]
    body["角色与服装"]["角色"]["气质与表情基调"] = plan["vibe"]
    body["整体氛围与情绪传达"].update(直观视觉情绪=plan["alluring_intent"], 故事悬念与张力=shot["direction"]["反差"])
    body["动态动作库"]["关键词"] = shot["hook"]
    return receipt, plan


class ImageDelivery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name).resolve()
        self.receipt, self.plan = image_plan(self.path)
        self.shot = self.plan["shots"][0]
        self.evidence = deepcopy(self.shot["review"])
        self.card = self.shot["action_json"][ROOT]

    def compile(self, *attachments):
        (self.path / "设计卡.json").write_text(json.dumps(self.plan, ensure_ascii=False))
        cli.record_preflight(self.path, self.plan)
        return cli.compile_and_lint(self.path, attachments)

    def test_direction_reaches_only_the_right_fields(self):
        mood = self.card["整体氛围与情绪传达"]
        for section, field in [
            (mood, "直观视觉情绪"), (mood, "故事悬念与张力"),
            (self.card["角色与服装"]["角色"], "气质与表情基调"),
            (self.card["动态动作库"], "关键词"),
        ]:
            with self.subTest(field=field):
                original = section[field]
                section[field] = "朋友看着她安静地坐着"
                mood["感官通感暗示"] = original
                with self.assertRaisesRegex(ValueError, field):
                    self.compile()
                section[field] = original

    def test_selected_concept_must_survive_in_visible_fields(self):
        option = self.plan["brief"]["候选"][0]
        for k in ("剪裁", "身形", "动作", "神态", "氛围"):
            old = option[k]
            with self.subTest(k=k):
                option[k] = "侧窗的暖光落在窄镜框上"
                self.card["整体氛围与情绪传达"]["感官通感暗示"] = option[k]
                with self.assertRaisesRegex(ValueError, k):
                    self.compile()
            option[k] = old

    def test_no_empty_or_identical_proposals_even_when_titles_differ(self):
        brief = self.plan["brief"]
        brief["方向"] = "探索"
        brief["用户限定"] = ""
        brief["候选"][0]["剪裁"] = "大方领露出两侧锁骨"
        brief["候选"][0]["侧重"] = "造型"
        brief["候选"].extend([option("姿态", "保持侧面", "握住门框和回望"),
                              option("交流", "对镜而立", "斜线镜框和嘴角")])
        for key in ("剪裁", "身形", "动作", "神态", "氛围"):
            previous = [o[key] for o in brief["候选"]]
            for o in brief["候选"]:
                o[key] = previous[0]
            with self.subTest(k=key), self.assertRaisesRegex(ValueError, key):
                cli.image_prompt.preflight(self.plan)
            for o, old in zip(brief["候选"], previous, strict=True):
                o[key] = old
        brief["候选"][2]["氛围"] = ""
        with self.assertRaisesRegex(ValueError, "氛围"):
            cli.image_prompt.preflight(self.plan)

    def test_user_boundaries_and_genuine_free_styling(self):
        brief = self.plan["brief"]
        self.compile()
        brief["用户限定"] = ""
        with self.assertRaisesRegex(ValueError, "露肤"):
            cli.image_prompt.preflight(self.plan)
        brief["候选"][0]["剪裁"] = "短上衣和裙腰之间露出一段侧腰"
        cli.image_prompt.preflight(self.plan)
        brief["候选"][0]["剪裁"] = "外套口袋露出银色金扣"
        with self.assertRaisesRegex(ValueError, "露肤"):
            cli.image_prompt.preflight(self.plan)
        brief["候选"][0]["剪裁"] = "长袖上衣完全遮住肩腰腿部"
        with self.assertRaisesRegex(ValueError, "露肤"):
            cli.image_prompt.preflight(self.plan)

    def test_new_vetoes_and_invalid_overrides(self):
        for flag in ("身形不清", "表演被动", "氛围脱节", "仅有反差"):
            self.shot["review"]["否决项"] = [flag]
            with self.assertRaisesRegex(ValueError, "命中否决"):
                self.compile()
        self.shot["review"]["否决项"] = []
        self.shot["画面变化"] = {"剪裁": "改为另一套衣服"}
        with self.assertRaisesRegex(ValueError, "画面变化"):
            self.compile()

    def test_vibe_part_of_preflight(self):
        before = cli.decision_digest(self.plan)
        self.plan["vibe"] = "换成另一种气质"
        self.assertNotEqual(before, cli.decision_digest(self.plan))

    def test_later_shots_need_their_own_visible_performance(self):
        second = deepcopy(self.shot)
        second.update(id="P02", hook="第二张手势截住窗光", 画面变化={"神态": "左眼笑闭右眉微微一挑"})
        second["action_json"][ROOT]["动态动作库"]["关键词"] = second["hook"]
        self.plan["shots"].append(second)
        with self.assertRaisesRegex(ValueError, "P02.*神态"):
            cli.build(self.path, self.plan)
        second["action_json"][ROOT]["动态动作库"]["动作选项"]["人物表情神态"]["神态气质"] = second["画面变化"]["神态"]
        self.assertIn("P02.md", cli.build(self.path, self.plan))

    def test_preflight_required_and_changes_need_fresh_check(self):
        path = self.path / "设计卡.json"
        path.write_text(json.dumps(self.plan))
        with self.assertRaisesRegex(ValueError, "preflight"):
            cli.compile_and_lint(self.path, [])
        cli.record_preflight(self.path, self.plan)
        self.shot["direction"]["保留关系"] = "改用落座瞬间的折线"
        path.write_text(json.dumps(self.plan))
        with self.assertRaisesRegex(ValueError, "preflight"):
            cli.compile_and_lint(self.path, [])
        self.compile()

    def test_intent_is_not_a_copy_of_visual_description(self):
        self.plan["alluring_intent"] = self.card["动态动作库"]["整体视觉"] + "。"
        with self.assertRaisesRegex(ValueError, "创作目的"):
            self.compile()

    def test_preflight_needs_camera_mode(self):
        self.plan["shooting_mode"] = ""
        with self.assertRaisesRegex(ValueError, "shooting_mode"):
            cli.image_prompt.preflight(self.plan)

    def test_brief_before_filling_json(self):
        self.shot["action_json"] = cli.image_prompt.schema()
        brief = self.plan["brief"]
        brief["方向"] = "探索"
        brief["用户限定"] = ""
        brief["候选"][0]["剪裁"] = "大方领露出两侧锁骨"
        brief["候选"][0]["侧重"] = "造型"
        brief["候选"].append(option("姿态", "站在逆光处收肩", "转肩与光的切面"))
        with self.assertRaisesRegex(ValueError, "候选"):
            cli.image_prompt.preflight(self.plan)
        brief["候选"].append(option("交流", "视线贴着镜面", "镜缘让出近眼"))
        cli.image_prompt.preflight(self.plan)
        for k, value in [("侧重", "造型"), ("方案", "站在逆光处收肩"), ("同框依据", "转肩与光的切面")]:
            with self.subTest(k=k):
                prev = brief["候选"][2][k]
                brief["候选"][2][k] = value
                with self.assertRaisesRegex(ValueError, "候选"):
                    cli.image_prompt.preflight(self.plan)
                brief["候选"][2][k] = prev

    def test_veto_cannot_be_outvoted(self):
        for target in [self.plan["brief"]["候选"][0], self.shot["review"]]:
            for veto in [None, ["装饰替代"], ["常规通勤"], "通过"]:
                target["否决项"] = veto
                with self.assertRaisesRegex(ValueError, "否决"):
                    self.compile()
            target["否决项"] = []
        self.compile()

    def test_separate_leads_and_bound_evidence(self):
        ids = self.plan["candidates_opened"]
        for key, value in [("造型图", ids[4]), ("表现图", ids[1]), ("主导图", ids[0]),
                           ("造型图", ids[0]), ("表现图", ids[2])]:
            with self.subTest(key=key, value=value):
                old = self.shot["direction"][key]
                self.shot["direction"][key] = value
                with self.assertRaisesRegex(ValueError, "主导图|分工|贡献"):
                    self.compile()
                self.shot["direction"][key] = old

    def test_rejected_looks_even_with_new_paperwork(self):
        clothing = self.card["角色与服装"]["服装"]
        for quote in ["细密罗纹向腰间金扣斜收", "领边一线黑珠弯成短弧"]:
            clothing["配饰"] = quote
            self.shot["review"]["造型原句"] = quote
            self.plan["contributions"][1]["quote_in_prompt"] = quote
            with self.assertRaisesRegex(ValueError, "造型原句"):
                self.compile()

    def test_detail_cannot_replace_outline_or_performance(self):
        for field, quote in [("轮廓原句", OBS[2][-1]), ("表现原句", OBS[4][-1])]:
            self.shot["review"][field] = quote
            with self.assertRaisesRegex(ValueError, field):
                self.compile()
            self.shot["review"][field] = self.evidence[field]

    def test_lead_must_keep_its_design_through_compilation(self):
        for field in ("造型落点", "姿态落点", "表现落点", "机位落点"):
            with self.subTest(field=field):
                before = self.shot["direction"][field]
                self.shot["direction"][field] = "原来设计的主线已消失"
                with self.assertRaisesRegex(ValueError, "落点"):
                    self.compile()
                self.shot["direction"][field] = before

    def test_each_image_needs_own_retention_check(self):
        self.shot["retention"].pop(self.plan["candidates_opened"][0])
        with self.assertRaisesRegex(ValueError, "retention"):
            self.compile()

    def test_review_must_be_specific_and_in_the_right_section(self):
        for k, value in [("表现原句", OBS[0][-1]), ("构图原句", OBS[1][-1]),
                         ("造型原句", "提花袖（并未出现）"), ("去掉后损失", ""), ("判定", "退回")]:
            with self.subTest(k=k):
                old = self.shot["review"][k]
                self.shot["review"][k] = value
                with self.assertRaisesRegex(ValueError, k):
                    cli.build(self.path, self.plan)
                self.shot["review"][k] = old

    def test_missing_relation_or_invalid_lead(self):
        for k, value in [("主导图", "D999"), ("反差", "正装的距离感"), ("保留关系", "")]:
            with self.subTest(k=k):
                old = self.shot["direction"][k]
                self.shot["direction"][k] = value
                with self.assertRaisesRegex(ValueError, k):
                    cli.build(self.path, self.plan)
                self.shot["direction"][k] = old

    def test_review_stays_out_of_the_delivery(self):
        text = cli.build(self.path, self.plan)["P01.md"]
        self.assertNotIn(self.shot["review"]["去掉后损失"], text)
        self.assertNotIn(self.plan["brief"]["选择理由"], text)
        self.assertNotIn(self.shot["direction"]["主导图"], text)

    def test_complete_delivery(self):
        result = self.compile()
        self.assertEqual(result["files"], ["P01.md"])
        self.assertEqual(len(result["trace"]["P01"]), 6)
        routes = result["创意核对"]["P01"]
        self.assertEqual(len(routes), 9)
        self.assertEqual(routes["hook"], ["动态动作库", "关键词"])
        for row in self.plan["contributions"]:
            path = result["trace"]["P01"][row["id"]]
            value = self.shot["action_json"]
            for segment in path:
                value = value[segment]
            self.assertIn(row["quote_in_prompt"], value)
        out = (self.path / "P01.md").read_text()
        self.assertNotIn("{{", out)
        self.assertIn("9:16", out)
        self.assertIn("本次无参考图", out)
        self.assertNotIn("可见事实", out)
        self.assertEqual(json.loads(out.split("## 5. JSON动作卡\n")[1]), self.shot["action_json"])
        self.assertFalse((self.path / "P01.txt").exists())
        self.assertTrue(
            cli.strict_check(
                self.path / "设计卡.json", [("P01.md", out + "X")], "image", self.path / "抽图.json"
            )
        )
        self.assertEqual(self.compile()["files"], result["files"])

    def test_unchanged_originals(self):
        for file, digest in (
            ("mode_template.json", "d4aaecb54649e3b4879f26147428fbec9de2d7abac5455632d9c892225fd6dbf"),
            ("prompt_template.md", "ed6fcfb44e5f125a61f8136111b6a340cc482c8b08e8dd9da8b434c8d946c5ca"),
        ):
            self.assertEqual(hashlib.sha256((cli.ROOT / "templates" / file).read_bytes()).hexdigest(), digest)

    def test_no_internal_material_or_unbound_images(self):
        for wrong in ("参考图1锁定角色", "图库D341的服装", "读取/Users/test/role.png"):
            self.card["角色与服装"]["来源"] = wrong
            with self.assertRaises(ValueError):
                self.compile()

    def test_missing_facets_on_second_shot(self):
        second = deepcopy(self.shot)
        second.update(id="P02", hook="扶椅转头", quote_in_prompt=OBS[4][-1])
        self.plan["shots"].append(second)
        second["action_json"][ROOT]["周边环境与空间"]["背景物件与道具"] = "木桌边缘"
        with self.assertRaisesRegex(ValueError, "P02"):
            self.compile()

    def test_template_defaults_are_not_reference_contributions(self):
        self.plan["contributions"][0]["quote_in_prompt"] = "普通手机生活直出"
        with self.assertRaisesRegex(ValueError, "逐图贡献"):
            self.compile()

    def test_profile_is_verbatim_and_not_a_second_template(self):
        self.plan["profile_prompt"] = "档案原文 {{ACTION_JSON}} 保留"
        self.compile()
        text = (self.path / "P01.md").read_text()
        self.assertEqual(text.count(self.plan["profile_prompt"]), 1)
        self.assertEqual(text.count(ROOT), 1)

    def test_identity_reference_requires_visual_profile(self):
        self.plan["reference_rules"] = ["只参考服装", "多视图角色板，锁定五官与发型"]
        self.plan["profile_prompt"] = "  "
        with self.assertRaisesRegex(ValueError, "人物档案"):
            cli.build(self.path, self.plan)
        self.plan["identity_refs"] = [2]
        with self.assertRaisesRegex(ValueError, "人物档案"):
            cli.build(self.path, self.plan)
        self.plan["profile_prompt"] = "中分酒红长卷发，眼尾平缓延伸，下颌线向圆润的下巴收窄。"
        text = cli.build(self.path, self.plan)["P01.md"]
        self.assertIn("## 4. 人物档案\n" + self.plan["profile_prompt"] + "\n## 5.", text)
        self.plan["identity_refs"] = [3]
        with self.assertRaisesRegex(ValueError, "identity_refs"):
            cli.build(self.path, self.plan)

    def test_clothing_alone_needs_no_profile(self):
        self.plan.update(reference_rules=["只参考外套的剪裁"], identity_refs=[])
        self.assertIn("P01.md", cli.build(self.path, self.plan))

    def test_all_modes(self):
        for mode in ("他拍", "前置自拍", "对镜自拍", "后置自拍", "固定支架"):
            self.plan["shooting_mode"] = mode
            self.card["动态动作库"]["镜头语言"]["拍摄方式"] = mode
            self.card["动态动作库"]["执行指令"] = f"本张仅按{mode}取景，侧身回头"
            self.assertIn(mode, cli.build(self.path, self.plan)["P01.md"])

    def test_reject_missing_field_bad_pair_repeated_or_external_quote(self):
        def invalid(key, field, bad):
            original = key[field]
            key[field] = bad
            with self.assertRaises(ValueError):
                self.compile()
            key[field] = original

        invalid(self.card, "场景基础", {})
        invalid(self.card["角色与服装"]["服装"], "下装", "待填")
        invalid(self.shot["pose_camera"], "ref", "D999")
        invalid(self.shot["pose_camera"], "camera_quote", OBS[4][-1])
        invalid(self.card["动态动作库"]["镜头语言"], "拍摄方式", "对镜自拍")
        invalid(self.plan["contributions"][0], "quote_in_prompt", "高端智能手机原生相机")
        invalid(self.plan["contributions"][0], "quote_in_prompt", OBS[1][-1])
        invalid(self.plan, "contributions", self.plan["contributions"][1:])
        self.assertFalse((self.path / "P01.md").exists())

    def test_group_and_user_inputs(self):
        second = deepcopy(self.shot)
        second.update(id="P02", hook="撑椅抬头让发丝滑落", framing_angle="中近景裁至上臂")
        self.plan["shots"].append(second)
        with self.assertRaises(ValueError):
            self.compile()
        body = second["action_json"][ROOT]["动态动作库"]
        body.update(关键词=second["hook"], 动作名称="收肩抬眼", 整体视觉="窗前停住半秒，余光扫向窗台")
        body["动作选项"]["人物动作骨架"].update(
            整体体位="坐直后向前靠近镜头", 头部="下巴轻抬，发丝垂到脸侧", 右手="右手停在窗边整理发夹"
        )
        body["镜头语言"].update(景别构图="镜头收近，只有一侧肩线入画", 离镜距离="手臂以内的近景")
        second["action_json"][ROOT]["角色位置与构图模块"]["人物相对裁切"]["下边界"] = "下沿停在上臂外侧"
        self.plan["profile_prompt"] = "用户指定人物档案"
        self.plan["reference_rules"] = ["只保持身份与五官"]
        for shot in self.plan["shots"]:
            shot["action_json"][ROOT]["角色与服装"]["来源"] = "图1保持身份，服装按文内设定"
        with self.assertRaises(ValueError):
            self.compile()
        with self.assertRaises(ValueError):
            self.compile(self.receipt["references"][0]["file"])
        file = self.path / "user.png"
        from PIL import Image
        Image.new("RGB", (32, 32), "green").save(file)
        self.assertEqual(self.compile(file)["files"], ["P01.md", "P02.md"])
        for name in ("P01.md", "P02.md"):
            text = (self.path / name).read_text()
            self.assertIn("图1", text)
            self.assertIn("只保持身份与五官", text)
            self.assertIn("用户指定人物档案", text)
