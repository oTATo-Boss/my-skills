"""Reproduce v8 failures with the original template and synthetic text only."""
from copy import deepcopy
import tempfile
from pathlib import Path
import unittest

import compile_prompt as cli
import image_prompt as ip
import lint_prompt
from test_image_prompt import image_plan


class Regression(unittest.TestCase):
    def test_visibility(self):
        rows = cli.library()
        for r in rows.values():
            self.assertIn('frame', r['visual'])
            if not r['visual']['frame']['eyes']:
                self.assertFalse(cli.eligible(r, "表情与眼神"))
        for rid in ('D054', 'D207', 'D317', 'D327'):
            self.assertFalse(cli.selector.observation(rows[rid], "gaze"))
        self.assertTrue(cli.eligible(rows['D054'], '动作姿态与机位构图'))
        self.assertNotIn("直视", cli.selector.record_text(rows['D054']))

    def test_attachment(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"external.png"
            with Image.open(cli.ROOT/cli.library()['D054']['file']) as im:
                im.resize((320,430)).save(path)
            self.assertTrue(lint_prompt.check_attachments([str(path)]))

    def test_render_modes(self):
        for mode in ip.MODES:
            text = ip.mode_template(mode)
            self.assertIn(mode, text)
            if mode == "对镜自拍":
                self.assertNotIn('以及拍摄设备入画', text)
            if mode == "前置自拍":
                self.assertNotIn("后置主摄",text)
            self.assertNotIn("轻微低机位为主", text)

    def test_swap(self):
        with tempfile.TemporaryDirectory() as d:
            _, p = image_plan(Path(d).resolve())
            q = deepcopy(p)
            q["profile_prompt"] = "成年，深棕发"
            ip.identity_only(p,q)
            q["shots"][0]["action_json"][ip.ROOT_KEY]["动态动作库"]["执行指令"]="以脸为主，普通穿搭"
            with self.assertRaisesRegex(ValueError,"执行指令"):
                ip.identity_only(p,q)

    def test_digest(self):
        with tempfile.TemporaryDirectory() as d:
            _, p = image_plan(Path(d).resolve())
            p["version"] = 9
            for key in ("执行指令","视觉重心分布","整体视觉","上边界","上装","右手"):
                q = deepcopy(p)
                node = q['shots'][0]['action_json']
                path = next(k for k,v in ip.field_values(node) if k[-1]==key)
                for k in path[:-1]:
                    node=node[k]
                node[key]="普通穿搭目录，只看扣子"
                self.assertNotEqual(cli.decision_digest(q),cli.decision_digest(p),key)

    def test_identity_attachment_cannot_redirect_pose(self):
        p = dict(reference_rules=['仅身份'], identity_refs=[1])
        with self.assertRaises(ValueError):
            ip.identity_only(p, dict(p,reference_rules=['仅身份，并将姿势改成正面站直']))

    def test_directed_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            _, p = image_plan(Path(d).resolve())
            b = p["brief"]
            b["候选"][0].update(展示范围="颈部至大腿", 主次关系="低领收向胸下的斜线", 覆盖方式="不透全衬和安全裤")
            b["用户限定"] = "不露脸"
            ip.check_options(b, current=True)
            b["用户限定"] = ""
            with self.assertRaisesRegex(ValueError, "定向"):
                ip.check_options(b, current=True)

    def test_no_face_mirror_and_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d).resolve()
            _, p = image_plan(folder)
            p.update(version=9,shooting_mode="对镜自拍")
            s = p['shots'][0]
            f = s['frame'] = dict(可见性='不露脸',主视觉='斜领沿肩线收至腰间',上界='手机遮脸',下界='取至膝盖',持机关系='右手握手机拍镜中倒影',同源保留=s['direction']['姿态落点'],身份线索='深棕长发')
            p["brief"]["候选"][0].update(展示范围="肩至膝盖",主次关系=f["主视觉"],覆盖方式="不透内衬")
            body=s['action_json'][ip.ROOT_KEY]
            a=body[ip.ACT]
            a.update(执行指令='对镜自拍，'+f['主视觉'],整体视觉=f['主视觉'])
            a['镜头语言']['拍摄方式']='对镜自拍，'+f['持机关系']
            cam=body['角色位置与构图模块']
            cam['人物相对裁切'].update(上边界=f['上界'],下边界=f['下界'])
            cam['多角色交互与排列']['视觉重心分布']=f['主视觉']
            cam['角色姿态与朝向']['视线焦点']='手机遮挡不可见'
            face=a['动作选项']['人物表情神态']
            face.update(眼神控制='被遮住',嘴部细节='画外')
            ip.check_frame(p,s,body)
            face['眼神控制']='被遮住仍直视'
            with self.assertRaisesRegex(ValueError,'不露脸'):
                ip.check_frame(p,s,body)
            face['眼神控制']='被遮住'
            for obj,key in [(a,'执行指令'),(a,'整体视觉'),(cam['多角色交互与排列'],'视觉重心分布')]:
                old=obj[key]
                obj[key]='对镜自拍，正中央只看服装上的扣子'
                with self.assertRaisesRegex(ValueError,'主视觉'):
                    ip.check_frame(p,s,body)
                obj[key]=old

    def test_v9_end_to_end(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d).resolve()
            _, p = image_plan(folder, version=9)
            shot = p["shots"][0]
            f = shot["frame"] = dict(可见性="露脸", 主视觉="斜领沿肩线收至腰间", 上界="头顶少许空间", 下界="下沿到腰部",
                                    持机关系="朋友用手机拍摄", 同源保留=shot["pose_camera"]["pose_quote"], 身份线索="保留侧脸")
            p["brief"]["候选"][0].update(展示范围="上身侧面", 主次关系=f["主视觉"], 覆盖方式="长袖外套")
            body = shot["action_json"][ip.ROOT_KEY]
            a = body[ip.ACT]
            a.update(执行指令="他拍，" + f["主视觉"], 整体视觉=f["主视觉"])
            a["镜头语言"]["拍摄方式"] = "他拍，" + f["持机关系"]
            cam = body["角色位置与构图模块"]
            cam["人物相对裁切"].update(上边界=f["上界"], 下边界=f["下界"])
            cam["多角色交互与排列"]["视觉重心分布"] = f["主视觉"]
            (folder/"设计卡.json").write_text(json.dumps(p))
            cli.record_preflight(folder,p)
            cli.compile_and_lint(folder,[])
            doc = (folder/"P01.md").read_text()
            self.assertEqual(ip.read_document(doc),body)
            a["整体视觉"] += "只展示服装上的扣子"
            with self.assertRaisesRegex(ValueError, "preflight"):
                cli.build(folder,p)
