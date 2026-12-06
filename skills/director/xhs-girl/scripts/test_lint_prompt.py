"""Behavioral checks for the mechanical prompt linter."""
import importlib.util
from pathlib import Path
import unittest

ENGINE = Path(__file__).with_name("lint_prompt.py")

GOOD_ZH = (
    "3:4竖幅，图1保持她的五官、脸型、原肤色和发型，其余造型按本次设计。朋友拿手机在她右前方齐胸高度近距拍，"
    "取景从头顶到大腿中部。她坐在洗衣房折叠台边缘，重心落在左侧臀部，左手撑着台面，右手刚把一件叠好的白T恤"
    "放进藤编筐，肩线向镜头一侧打开，腰侧显出一段柔和弧线。她转回头，眼睛直视镜头，眼尾微微弯起，嘴角一侧先笑，"
    "唇中间有一点水光。面中透着蜜桃色腮红，鼻尖和颧骨有细小高光，耳侧几缕碎发落在银色小耳圈前。她穿浅灰罗纹"
    "短款开衫，前两颗扣子没扣，露出白色细肩带内搭的蕾丝边，下身是深蓝高腰直筒牛仔裤，裤腰贴合，膝盖处有自然折痕。"
    "台面上有半瓶洗衣液、一卷没撕完的烘干纸和她的手机，筐边搭着一只袜子。身后两台滚筒洗衣机一台正在转，圆窗里"
    "能看到翻滚的毛巾，墙上贴着手写的使用时间表，远处一个人背对镜头在取衣服，不露正脸。顶上的日光灯管从她左上方"
    "照下来，混合门口进来的下午日光从右侧打亮脸和肩，台面上留下她手臂的短影。手机主摄近距透视，小底深景深，"
    "背景洗衣机和时间表清晰可辨并随距离自然减弱，保留真实肤质纹理和轻微的手机直出颗粒，整体色彩清爽干净，"
    "灰、白、深蓝之间有明确层次，人物比背景更亮更醒目，不做奶油虚化。"
)


class LintPromptTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("lint_prompt", ENGINE)
        self.engine = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.engine)

    def test_specific_prompt_passes(self):
        fails, _ = self.engine.lint(GOOD_ZH)
        self.assertEqual(fails, [])

    def test_banned_words_fail_but_negated_forms_pass(self):
        fails, _ = self.engine.lint(GOOD_ZH + " cinematic, 8k masterpiece")
        self.assertTrue(any("禁用词" in f for f in fails))
        self.assertEqual(self.engine.find_banned("zero creamy bokeh, 无奶油虚化"), [])
        self.assertIn("bokeh", self.engine.find_banned("soft creamy bokeh background"))

    def test_explicit_camera_technique_does_not_fail(self):
        fails, warns = self.engine.lint(GOOD_ZH + "。用慢门保留她身后的运动光轨。")
        self.assertEqual(fails, [])
        self.assertTrue(any("慢门" in warning for warning in warns))

    def test_self_containment_and_body_rules_fail(self):
        fails, _ = self.engine.lint(GOOD_ZH.replace("3:4竖幅", "3:4竖幅，其余同上，保持原身材比例"))
        self.assertTrue(any("身材" in f for f in fails))

    def test_leftover_template_labels_fail(self):
        fails, _ = self.engine.lint("【1 输入与身份】" + GOOD_ZH)
        self.assertTrue(any("占位符" in f for f in fails))

    def test_missing_light_direction_and_eyes_fail(self):
        fails, _ = self.engine.lint("她站在店里穿白裙。" * 40)
        joined = " ".join(fails)
        self.assertIn("光源", joined)
        self.assertIn("眼睛", joined)
        self.assertIn("拍", joined)

    def test_length_bounds(self):
        fails, _ = self.engine.lint("手机拍，眼睛直视，左侧窗光，景深。")
        self.assertTrue(any("长度" in f for f in fails))
        # Rich ~550-700 char prompts should pass without length warning or failure
        fails, warns = self.engine.lint(GOOD_ZH + GOOD_ZH[:250])
        self.assertEqual(fails, [])
        self.assertFalse(any("长度" in w for w in warns))
        fails, _ = self.engine.lint(GOOD_ZH * 5)
        self.assertTrue(any("长度" in f for f in fails))

    def test_vague_labels_warn(self):
        _, warns = self.engine.lint(GOOD_ZH + "精致妆容，氛围感。")
        self.assertTrue(any("空泛" in w for w in warns))

    def test_high_contrast_flash_and_wide_angle_pass(self):
        flash_prompt = (
            "3:4竖幅，图1保持她的五官、脸型、原肤色和酒红长卷发。极近距离0.5x超广角手机前置微微俯拍，"
            "脸和伸向镜头的手占满大半画面。她穿黑色蕾丝拼接修身上衣，颈间戴一条细黑蕾丝颈链和银色小十字架，"
            "右手做了黑长美甲轻轻比在眼角旁，微微歪头抬眼直视镜头，眼周水光微亮，腮红从眼下扫到鼻梁，"
            "嘴唇微张带清透水光。正面机顶强直闪直接打亮脸庞、锁骨与发丝，身后室内环境压暗成深黑高反差，"
            "保留轻微闪光高光晕染与细腻胶片颗粒，画面通透吸睛。"
        )
        fails, _ = self.engine.lint(flash_prompt)
        self.assertEqual(fails, [])

    def test_density_warnings_fire_on_flat_prompt_and_stay_quiet_on_rich_prompt(self):
        flat_prompt = (
            "3:4竖幅，图1保持她的五官、脸型、原肤色和长发。朋友拿镜头在她正前方平拍，取景从头顶到膝盖。"
            "她站在浅色墙边穿一件纯白上衣和一条黑色短裙，双手自然垂在身侧，正面直视镜头，表情平静。"
            "背景是浅色墙面和街道，背景可辨，左侧日光均匀照亮人物，整体清晰自然，肤色柔和，光线均匀。"
            "画面干净整洁，构图端正，人物位于画面正中央，没有杂物干扰，色彩淡雅，整体看着清爽舒适。"
            "她站在原地面朝镜头，衣服平整，头发顺滑垂落，背景线条平直，整体保持简单耐看的日常记录效果。"
        )
        fails, warns = self.engine.lint(flat_prompt)
        self.assertEqual(fails, [])
        joined = " ".join(warns)
        self.assertIn("材质", joined)
        self.assertIn("手部微动作", joined)
        self.assertIn("构图与光学层次", joined)

        _, rich_warns = self.engine.lint(GOOD_ZH)
        self.assertFalse(any("信息密度提醒" in w for w in rich_warns))
        self.assertFalse(any("测绘说明书提醒" in w for w in rich_warns))

        _, survey_warns = self.engine.lint(GOOD_ZH + " 距她约七十厘米，画面往左倾几度。")
        self.assertTrue(any("测绘说明书提醒" in w for w in survey_warns))

    def test_everyday_iphone_deep_dof_passes_and_wallpaper_phrases_warn(self):
        everyday_prompt = (
            "3:4竖幅，真实iPhone手机原相机抓拍，完全无单反虚化、无精修滤镜。图1保持她的五官、脸型、原肤色和酒红长卷发。"
            "朋友站着拿手机从高机位广角俯拍她斜坐蜷腿的全身画面，手机小底深景深让前景原木排椅到背景浅灰水泥墙、"
            "裸露银色金属电线管与灰色电源插座全部清晰自然。她穿深炭灰配米白费尔岛提花修身针织短袖连衣短裙与同色袖套，"
            "左手腕戴一块普通黑色方形智能手表，脚穿波点中筒袜与驼色厚底毛绒拖鞋。身旁木椅放着带毛绒潮玩公仔挂件的"
            "深棕褶皱软皮包，她一手轻拎另一只蓝色毛绒挂件，斜靠水泥墙仰头直视高处镜头，神态松弛可爱。"
            "全程为普通室内冷白日光灯日常照明，略低饱和日常冷灰调，保留自然肤质与轻微手机直出噪点。"
        )
        fails, warns = self.engine.lint(everyday_prompt)
        self.assertEqual(fails, [])
        self.assertEqual(warns, [])

        _, ai_warns = self.engine.lint(everyday_prompt + " 柔光光晕打出发丝轮廓光，水光肌与清透底妆。")
        self.assertTrue(any("去AI壁纸提醒" in w for w in ai_warns))


    def test_film_and_dappled_light_recipes_pass_cleanly(self):
        film_prompt = (
            "3:4竖幅，图1保持她的五官、脸型、原肤色和黑长直发。朋友拿卡片机在桌对面近距离斜侧拍，"
            "前景带一点深色木桌沿、半杯冰美式玻璃杯和随意放着的耳机。她穿米白色粗针织开衫内搭炭灰蕾丝吊带，"
            "下装搭水洗浅蓝牛仔裤，耳畔细银耳环和细项链微亮，指尖涂低饱和裸粉甲油。"
            "她微侧身靠在木椅背上，一手轻托下巴并拨开颊边碎发，偏头抬眼直视镜头，眼神松弛带笑意、唇面水润微亮。"
            "午后斜射窗光穿过树叶在浅米墙面和她肩头落出柔和光斑，背景深木书柜与窗框留白层次分明。"
            "整体呈现富士日系胶片倾向，暗部微抬带极淡青灰、高光柔和滚落，保留细腻有机胶片颗粒与真实皮肤纹理，不做单反虚化。"
        )
        fails, warns = self.engine.lint(film_prompt)
        self.assertEqual(fails, [])
        self.assertEqual(warns, [])


if __name__ == "__main__":
    unittest.main()
