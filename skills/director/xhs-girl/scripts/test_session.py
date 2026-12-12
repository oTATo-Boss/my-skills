"""Contract tests for the standalone local reference workflow (no generation)."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT / "scripts/compile_prompt.py"
DY = ROOT.name == "dy-girl"
COUNT = 6 if DY else 8


# Synthetic examples follow the same facet order as the corresponding draw.
OBSERVATIONS = [
    "木窗边靠着一把椅子，光斑落在扶手",
    "针织开衫只扣中间两颗，袖口上翻" if DY else "窗帘的投影落在画面左边的墙上",
    "银色耳环与金属发夹形成两处亮点",
    "视线向上直视镜头，下巴略向肩膀收",
    "斜坐木椅用左手撑住扶手，机位稍高",
    "暗部颗粒细密，亮面保留针织纹路" if DY else "手机在视线稍上方，近景轻微俯拍",
]
if not DY:
    OBSERVATIONS.extend(["侧窗光扫过右边脸颊，另一侧沉暗", "暗部颗粒细密，亮面保留针织纹路"])


class SessionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.manifest = {
            r["id"]: r for r in json.loads(next((ROOT / "assets").glob("*/manifest.json")).read_text())
        }

    def run_cli(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, str(ENTRY), *args], cwd=self.folder, capture_output=True, text=True
        )
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr + result.stdout)
        return result.stdout

    def test_grades(self):
        self.assertTrue(
            all(
                r.get("quality_tier") in {"S", "B"} and len(r["craft_dna"]) == 4
                for r in self.manifest.values()
            )
        )
        reviewed = [r for r in self.manifest.values() if r["quality_tier"] == "S"]
        self.assertGreaterEqual(len(reviewed), 4)
        self.assertTrue(all(r["craft_source"] == "original-review" for r in reviewed))

    def draw(self):
        raw = self.run_cli("draw", "--blind", "--seed", "87", "--avoid-recent", "0")
        self.assertNotIn("craft_dna", raw)
        items = json.loads(raw)["references"]
        self.assertEqual(len(set(i["id"] for i in items)), COUNT)
        for row in items:
            self.assertEqual(set(row), {"id", "role", "file"})
            self.assertTrue(Path(row["file"]).is_file())
            self.assertNotIn(self.manifest[row["id"]]["title"], row["file"])
        return [r["id"] for r in items]

    def test_blind_and_incomplete(self):
        self.draw()
        self.run_cli("unlock", ok=False)
        self.run_cli("compile_and_lint", ok=False)
        self.run_cli("draw", "--blind", ok=False)
        self.assertFalse((self.folder / "设计卡.json").exists())

    def test_binding(self):
        ids = self.draw()
        p = self.folder / "观察.json"
        data = json.loads(p.read_text())
        data["observations"] = dict.fromkeys(ids, "每张都写一样的袖口褶皱与脸颊亮光")
        p.write_text(json.dumps(data))
        self.run_cli("unlock", ok=False)
        data["observations"] = dict(zip(ids, OBSERVATIONS, strict=True))
        self.assertEqual(set(data), {"observations"})
        p.write_text(json.dumps(data))
        revealed = json.loads(self.run_cli("unlock"))
        self.assertEqual(list(revealed["craft_dna"]), ids)
        self.assertIn("light_physics", revealed["craft_dna"][ids[0 if DY else 6]]["details"])
        self.run_cli("unlock", ok=False)
        plan = self.folder / "设计卡.json"
        card = json.loads(plan.read_text())
        self.assertEqual([r["id"] for r in card["contributions"]], ids)
        self.assertNotIn("hero_ref", card)
        original = plan.read_text()
        card["unlock_token"] = "forged"
        plan.write_text(json.dumps(card))
        self.assertIn("unlock_token", self.run_cli("compile_and_lint", ok=False))

        plan.write_text(original)
        p.write_text("{}")
        self.assertIn("观察被改动", self.run_cli("compile_and_lint", ok=False))

    def test_receipt_tampering(self):
        self.draw()
        p = self.folder / "抽图.json"
        data = json.loads(p.read_text())
        data["references"].reverse()
        p.write_text(json.dumps(data))
        self.assertIn("回执已改变", self.run_cli("unlock", ok=False))

    def test_every_output_needs_all_facets(self):
        from compile_prompt import ROLES, validate_contributions

        ids = [f"id{i}" for i in range(len(ROLES))]
        quotes = [
            "窗外海面入画",
            "浅色墙角留白",
            "金色耳坠摇晃",
            "侧眼望向窗边",
            "单手轻扶椅背",
            "取景收到膝盖",
            "逆光穿透发丝",
            "细颗粒软反差",
        ][: len(ids)]
        rows = [dict(id=k, role=r, observed=q, quote_in_prompt=q) for k, r, q in zip(ids, ROLES, quotes)]
        texts = {"P01": "，".join(quotes), "P02": "，".join(quotes[1:] + ["木门向外半开"])}
        with self.assertRaisesRegex(ValueError, "P02"):
            validate_contributions(ids, rows, texts)
        rows[0]["quote_in_prompt"] = {"P01": quotes[0], "P02": "木门向外半开"}
        validate_contributions(ids, rows, texts)

    def test_strict_requires_session(self):
        result = subprocess.run(
            [sys.executable, str(ENTRY.with_name("lint_prompt.py")), "--strict", "-"],
            input="",
            capture_output=True,
            text=True,
        )
        self.assertIn("会话", result.stdout + result.stderr)
        self.assertNotEqual(result.returncode, 0)

    def test_roundtrip(self):
        for video in (False, True):
            with self.subTest(video=video):
                temp = tempfile.TemporaryDirectory()
                self.addCleanup(temp.cleanup)
                self.folder = Path(temp.name)
                mode = "video" if video else "image"
                receipt = json.loads(self.run_cli("draw", "--blind", "--seed", "97", "--mode", mode))
                ids = [r["id"] for r in receipt["references"]]
                notes = self.folder / "观察.json"
                card = self.folder / "设计卡.json"
                data = json.loads(notes.read_text())
                # Fixtures exercise field consistency only, never treated as a visual review.
                data["observations"] = dict(zip(ids, OBSERVATIONS, strict=True))
                notes.write_text(json.dumps(data))
                self.run_cli("unlock")
                plan = json.loads(card.read_text())
                plan.update(
                    shooting_mode="他拍",
                    vibe="日常",
                    palette_4layer="深棕木窗与浅灰上衣银色点缀暖光",
                    lighting_recipe="右侧窗光",
                    tier="发",
                    alluring_intent="转头瞬间头发在嘴角停住的生活感",
                )
                pose = "她侧坐木椅，左手撑住扶手，肩膀向右转，右手刚把头发拨到耳后，身体重心仍在左腿。"
                wear = "浅灰针织开衫只扣中间两颗纽扣，袖口挽起至手肘，袖管在臂弯堆出清楚的斜褶，内搭白色棉质衬衫。"
                styling = "银色耳环与金属发夹形成两处亮点，粉色唇面留一点水光，细碎发丝从耳后散下。"
                expression = "她抬眼直视镜头，下巴略向肩膀收，嘴角刚扬起来，眼睛里留一条窄亮的窗框倒影。"
                light = "右侧窗光照亮脸颊，背光面的皮肤纹理自然，深棕椅背压暗，针织线圈明暗分明，保留细微颗粒。手臂投影顺着椅面向左延伸，发梢亮边停在肩线外侧。"
                if DY and not video:
                    pose += "前景的左手指尖越过木扶手，手背靠近袖口，腕骨上方露出一截窄边，肩线顺着椅背微微起伏。镜头只收到膝盖上方，双膝自然斜向右侧，身后留出一条窄的椅背。左臂弯曲托住上身，肘尖朝向镜头外侧，指腹松松贴住扶手的木纹。右腕从耳边放下时还带着一点弧度，指间没有拿东西。手机在她斜前方停住，画面中心落在靠近窗户的那只眼睛上，发梢越过肩线仍能看清。"
                    wear += "衣领被转身的动作带得一边高一边低，前襟两片的针织方向在纽扣旁错开，靠近手背的折痕细，手肘处的褶皱较宽，腰侧留一点余量，随着她坐下在椅面边缘自然散开。"
                    styling += "发夹压住靠耳后的几缕短发，露出耳环上细细的一圈银色，靠近耳垂的小圆环映出窗前的暖白色。眼下的腮红从颧骨向两边淡开，眼尾的细线顺着睫毛方向略微上扬。"
                    expression += "她像刚听见有人在叫她，目光先于肩膀转过来，眼皮略抬，一侧眉梢稍高，唇边那缕发丝还贴着嘴角。瞳孔里亮点在同一边，鼻梁投下的浅影落在远离窗户的那侧，脸颊随笑意轻轻抬起。"
                    light += "光从右前方斜着越过眉峰，近侧耳环只在边缘闪一点，另一侧轮廓落在软阴影里。浅灰毛线随着肘部转折由亮到暗，白衬衫的领尖还能看见细密的线脚。保持手机直出的边缘锐度，暗部略带冷色，额头和鼻尖保留真实的亮度过渡，发丝在脸侧投下细影。"
                opening = (
                    "9:16竖幅手机他拍近景略俯拍，保持同一人五官，侧坐转肩，开衫半扣，窗光打亮领口。"
                )
                if video:
                    opening = "【参考素材】无。【内容】手机随手拍，0–8秒，" + opening
                elif ROOT.name == "x-girl":
                    opening = "<image1>" + opening
                shot = plan["shots"][0]
                shot.update(
                    hook="回头",
                    framing_angle="手机近距俯拍",
                    quote_in_prompt="袖管在臂弯堆出清楚的斜褶",
                    slots=dict(
                        opening=opening,
                        pose=pose,
                        wear=wear,
                        styling=styling,
                        expression=expression,
                        light=light,
                        background="背景只留木窗和深色椅背，柔和的窗帘投影落在画面左边。",
                    ),
                )
                quotes = (
                    [
                        "背景只留木窗和深色椅背",
                        "开衫只扣中间两颗纽扣",
                        "银色耳环与金属发夹",
                        "抬眼直视镜头",
                        "左手撑住扶手",
                        "保留细微颗粒",
                    ]
                    if DY
                    else [
                        "木窗和深色椅背",
                        "窗帘投影落在画面左边",
                        "银色耳环与金属发夹",
                        "抬眼直视镜头",
                        "左手撑住扶手",
                        "手机他拍近景略俯拍",
                        "右侧窗光照亮脸颊",
                        "保留细微颗粒",
                    ]
                )
                for row, q in zip(plan["contributions"], quotes, strict=True):
                    row["quote_in_prompt"] = q
                if DY:
                    shot["pose_camera"].update(camera_quote="手机他拍近景略俯拍", pose_quote="侧坐木椅")
                if video:
                    shot["video_prompt"] = "".join(shot["slots"].values())
                attachments = []
                if plan["engine"] == "qwen":
                    # Fixture only. Do not send this path to an image service.
                    fixture = self.folder / "role.png"
                    fixture.write_bytes(b"role-attachment-fixture")
                    attachments = ["--attachment", str(fixture)]

                def save():
                    card.write_text(json.dumps(plan, ensure_ascii=False))

                rows = plan["contributions"]
                for cut in [1, 3, COUNT - 1]:
                    plan["contributions"] = rows[:cut]
                    save()
                    self.assertIn("逐图贡献", self.run_cli("compile_and_lint", *attachments, ok=False))
                plan["contributions"] = rows
                for field, value in (
                    ("id", ids[-1]),
                    ("role", rows[-1]["role"]),
                    ("observed", "另一个观察"),
                    ("quote_in_prompt", quotes[-1]),
                    ("quote_in_prompt", quotes[-1] + "。"),
                    ("quote_in_prompt", "并未写入正文的细节"),
                ):
                    old = rows[0][field]
                    rows[0][field] = value
                    save()
                    self.assertIn("逐图贡献", self.run_cli("compile_and_lint", *attachments, ok=False))
                    rows[0][field] = old
                rows[0]["quote_in_prompt"] = {shot["id"]: quotes[0]}
                for key, bad in [
                    ("wear", "白色短袖和牛仔裤"),
                    ("styling", "只戴一副银色耳环"),
                    ("opening", "只有一个简单的开头"),
                    ("background", "木窗和椅背" * 55),
                ]:
                    orig = shot["slots"][key]
                    shot["slots"][key] = bad
                    save()
                    self.run_cli("compile_and_lint", ok=False)
                    shot["slots"][key] = orig
                save()
                self.run_cli(
                    "compile_and_lint", "--attachment", receipt["references"][0]["file"], ok=False
                )
                self.assertFalse((self.folder / (shot["id"] + ".txt")).exists())
                if attachments:
                    self.assertIn("角色附件", self.run_cli("compile_and_lint", ok=False))
                result = json.loads(self.run_cli("compile_and_lint", *attachments))
                out = self.folder / result["files"][0]
                self.assertEqual(out.read_text().strip(), "".join(shot["slots"].values()))
                out.write_text(out.read_text() + "改动")
                cmd = [
                    sys.executable,
                    str(ENTRY.with_name("lint_prompt.py")),
                    "--mode",
                    mode,
                    "--strict",
                    "--plan",
                    str(card),
                ]
                if DY:
                    cmd += ["--draw", str(self.folder / "抽图.json")]
                proc = subprocess.run(cmd + attachments + [str(out)], text=True, capture_output=True)
                self.assertIn("提交文本与编译结果不一致", proc.stdout)
                self.assertNotEqual(proc.returncode, 0)
