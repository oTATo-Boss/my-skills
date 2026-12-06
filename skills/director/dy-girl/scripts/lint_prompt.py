"""Mechanical pre-submit check for dy-girl image or video prompts. Exit 1 on any FAIL.

Run from the skill root:
    python3 scripts/lint_prompt.py prompt.txt
    python3 scripts/lint_prompt.py --mode video prompt.txt
    python3 scripts/lint_prompt.py - < prompt.txt

This catches mechanical problems only. Passing does not mean the picture/video is great;
the director checks in references/aesthetic-method.md (image) or references/video-method.md (video) still apply.
"""
import argparse
import re
import sys

NEGATION_ZH = ("无", "不", "没有", "避免", "禁止", "不要", "拒绝", "零", "严禁", "绝无", "杜绝", "而非")
NEGATION_EN = ("no ", "zero ", "without ", "avoid ", "not ", "never ")

BANNED_IMAGE_ZH = ("奶油虚化", "慢门", "光轨", "拖影", "电影感", "大片感",
                   "杰作", "8K", "8k", "冷白荧光", "影棚背景")
VIDEO_HARD_BANNED_ZH = ("电影感", "大片感", "奶油虚化", "影棚背景", "杰作", "8K", "8k")
VIDEO_STYLE_WARN_ZH = ("慢动作", "慢镜头", "升格慢放", "匀速上移", "匀速平推", "缓缓", "慢慢", "缓慢", "轻柔地")
VIDEO_STYLE_WARN_EN = ("slow motion", "slow-mo")

BANNED_EN = ("8k", "masterpiece", "cinematic", "editorial photography", "atmospheric lighting",
             "f/1.4", "f1.4", "creamy bokeh", "bokeh", "light trails",
             "best quality", "award-winning", "slow motion", "slow-mo")
CAMERA_CHOICES = {"慢门", "光轨", "拖影", "影棚背景", "奶油虚化", "f/1.4", "f1.4", "creamy bokeh", "bokeh", "light trails"}
FAIL_PHRASES = ("同上", "其余同上", "保持前一张", "保持原身材比例", "原身材比例", "same as above",
                "original body proportions", "same body proportions")
LONG_ARM_PHRASES = ("手臂高举", "高举手机", "前臂伸向画", "手臂伸向画")
FRONT_SELFIE = re.compile(r"前置[^。；\n]{0,8}自拍|自拍[^。；\n]{0,8}前置|front(?:-facing)? camera selfie", re.IGNORECASE)
IMAGE_PLACEHOLDERS = (r"\{\{", r"\}\}", r"TODO", r"XXX", r"_{3,}", r"【[^】]*】", r"<[^>]*填[^>]*>")
VIDEO_PLACEHOLDERS = (r"\{\{", r"\}\}", r"TODO", r"XXX", r"_{3,}", r"<[^>]*填[^>]*>")
VAGUE_ZH = ("精致妆容", "穿着漂亮", "氛围感", "高级感", "微笑看镜头", "美丽的", "完美身材")

CAMERA = ("手机", "前置", "后置", "主摄", "卡片机", "CCD", "相机", "镜头", "自拍", "对镜", "随手拍",
          "smartphone", "phone", "camera", "selfie", "compact")
BG_TREATMENT = (
    "景深", "背景可辨", "清晰可辨", "自然减弱", "压暗", "暗背景", "黑背景", "纯黑", "暗底",
    "柔光", "朦胧", "光晕", "留白", "高反差", "硬影", "直闪", "闪光", "自然光", "逆光", "暖暗", "日光",
    "微光", "胶片", "颗粒", "CCD", "光斑", "百叶窗", "霓虹", "床头灯", "暖灯", "暗调",
    "depth of field", "deep focus", "in focus", "readable", "sharp background",
    "dark background", "flash", "high contrast", "soft glow", "negative space", "film", "grain",
)
LIGHT = ("光", "灯", "闪", "日", "阳", "晴", "暗", "sun", "light", "flash", "lamp", "window", "daylight")
DIRECTION = ("左", "右", "侧", "前", "后", "顶", "上方", "斜", "背光", "逆光", "正面", "直闪", "机顶", "窗", "自然",
             "百叶窗", "光斑", "霓虹", "床头", "暖灯", "补光", "阴天", "天光",
             "left", "right", "side", "front", "behind", "overhead", "above", "backlit", "direct flash", "natural", "dappled")
EYES = ("眼", "视线", "直视", "看向", "望向", "抬眼", "抬眸", "垂眸", "斜睨",
        "不露整张脸", "不露整脸", "不露脸", "裁切在下颌", "裁切在下巴", "脖子以下", "锁骨以下",
        "gaze", "eyes", "looking", "stare", "wink")
MATERIALS = (
    "蕾丝", "针织", "毛呢", "牛仔", "皮", "缎", "丝", "纱", "棉", "罗纹", "褶皱", "毛绒",
    "丝袜", "过膝袜", "白袜", "黑丝", "白丝", "网纱", "金属", "银", "金", "珍珠", "格纹",
    "lace", "knit", "leather", "satin", "silk", "stockings", "plush", "metal", "silver",
)
HOOK_SYMBOLS = (
    "发箍", "猫耳", "兔耳", "眼镜", "手机壳", "美甲", "耳饰", "耳圈", "锁骨链", "项链", "choker", "项圈",
    "袜口", "勒肉", "蝴蝶结", "挂件", "发夹", "墨镜", "耳机", "纹身",
    "headband", "glasses", "phone case", "nails", "necklace", "choker", "bow", "stocking",
)
MICRO_ACTIONS = (
    "勾", "扯", "拉", "撩", "拨", "按", "撑", "扶", "托", "捏", "搭", "拎", "举", "遮", "咬", "歪头", "前倾", "吐舌", "wink",
    "tugging", "resting", "leaning", "holding", "tilting", "covering", "touching",
)
DYNAMIC_ANGLES = (
    "俯拍", "仰拍", "高位", "低位", "对镜", "斜", "前景", "半遮", "超广角", "0.5x", "蹲", "跪", "卧", "趴", "交叠",
    "high-angle", "low-angle", "mirror", "foreground", "wide-angle", "kneeling", "lying",
)
COLORS = (
    "黑", "白", "灰", "米", "奶", "棕", "咖", "红", "酒红", "粉", "蓝", "绿", "紫", "金", "银", "暗调", "冷调", "暖调", "深色", "浅色",
    "black", "white", "gray", "grey", "cream", "beige", "brown", "red", "burgundy", "pink", "blue", "silver", "gold", "warm", "cool",
)
TACTILE_CUES = (
    "紧绷", "微褶", "拉伸", "勒肉", "压痕", "贴合", "包裹", "肌理", "纹理", "高光", "水润", "泛红", "锁骨", "微光", "体温", "发丝",
    "tight", "creases", "tension", "skin texture", "collarbone", "glossy",
)
SURVEY_METRIC_RE = re.compile(
    r"(?:约|距[离镜人]?|离她)\s*[一二三四五六七八九十百半\d.]+\s*(?:厘米|公分|cm|米|度)|(?:左|右)倾几度|倾斜\s*[几\d]+\s*度",
    re.IGNORECASE,
)


def negated(text, start, english):
    # Check up to the nearest clause boundary within 28 chars so list negations like "严禁A、B或C" are respected
    window = text[max(0, start - 28):start].lower()
    clause = re.split(r"[。！？；\n]", window)[-1]
    marks = NEGATION_EN if english else NEGATION_ZH
    return any(mark in clause for mark in marks)


def find_terms(text, zh_terms, en_terms=()):
    hits = []
    lower = text.lower()
    for term in en_terms:
        for match in re.finditer(re.escape(term), lower):
            if not negated(lower, match.start(), True):
                hits.append(term)
                break
    for term in zh_terms:
        for match in re.finditer(re.escape(term), text):
            if not negated(text, match.start(), False):
                hits.append(term)
                break
    return sorted(set(hits))


def has_any(text, words):
    lower = text.lower()
    return any(word.lower() in lower for word in words)


def count_hits(text, words):
    lower = text.lower()
    return sum(1 for word in words if word.lower() in lower)


def front_selfie_arm_hits(text):
    return find_terms(text, LONG_ARM_PHRASES) if FRONT_SELFIE.search(text) else []


def check_style_terms(hits, fails, warns):
    banned = [term for term in hits if term not in CAMERA_CHOICES]
    camera = [term for term in hits if term in CAMERA_CHOICES]
    if banned:
        fails.append("禁用词或 AI 味写法未删除：" + "、".join(banned))
    if camera:
        warns.append("核对摄影效果是否为用户指定：" + "、".join(camera))


def is_allowed_video_bracket(tag):
    inner = tag[1:-1].strip()
    if inner in {"视频梗概", "参考素材", "内容", "影片质感", "素材锁定", "分镜", "30秒分镜"}:
        return True
    if re.match(r"^第[一二三四1-4]部分", inner) or re.match(r"^镜头\s*\d+", inner):
        return True
    return False


def measure(text, mode="image"):
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    words = len(re.findall(r"[A-Za-z][A-Za-z'\-/]*", text))
    if mode == "video":
        is_multishot = ("素材锁定" in text and "影片质感" in text)
        if words > cjk / 2:
            return "en", words, (160, 1100 if is_multishot else 720)
        return "zh", cjk + words, (260, 2600 if is_multishot else 1400)
    if words > cjk / 2:
        return "en", words, (120, 420)
    return "zh", cjk + words, (220, 750)


def lint_image(text):
    fails, warns = [], []
    check_style_terms(find_terms(text, BANNED_IMAGE_ZH, BANNED_EN), fails, warns)
    phrases = [p for p in FAIL_PHRASES if p.lower() in text.lower()]
    if phrases:
        fails.append("不自包含或越界的身材写法：" + "、".join(phrases))
    arm_hits = front_selfie_arm_hits(text)
    if arm_hits:
        fails.append("前置自拍禁止描写伸入画面的长臂：" + "、".join(arm_hits))
    marks = [p for p in IMAGE_PLACEHOLDERS if re.search(p, text)]
    if marks:
        fails.append("残留占位符或模板标记，请填成真实内容")
    lang, size, (low, high) = measure(text, "image")
    unit = "词" if lang == "en" else "字"
    if size < low * 0.8 or size > high * 1.3:
        fails.append(f"长度 {size}{unit}，远离建议范围 {low}–{high}{unit}")
    elif size < low or size > high:
        warns.append(f"长度 {size}{unit}，建议范围 {low}–{high}{unit}")
    if not has_any(text, CAMERA):
        fails.append("没有写谁在用什么拍（手机／卡片机／自拍／对镜等）")
    if not has_any(text, BG_TREATMENT):
        fails.append("没有写背景或光影处理方式（如暗底直闪压暗、柔光光晕、留白或景深等）")
    if not (has_any(text, LIGHT) and has_any(text, DIRECTION)):
        fails.append("没有写光源以及它从哪个方向照来")
    if not has_any(text, EYES):
        fails.append("没有写眼睛看向哪里")
    vague = [p for p in VAGUE_ZH if p in text]
    if vague:
        warns.append("空泛词需要换成具体可见描写：" + "、".join(vague))
    if count_hits(text, MATERIALS) < 2:
        warns.append("信息密度提醒：材质对比偏少，建议至少写出 2 种异质材质碰撞（如针织／蕾丝／皮质／丝袜／金属配饰等）")
    if not has_any(text, HOOK_SYMBOLS):
        warns.append("强钩子提醒：缺少高辨识度反差符号（如发箍、眼镜、玩偶手机壳、丝袜勒肉边界、长美甲或反差配饰）")
    if not has_any(text, MICRO_ACTIONS):
        warns.append("活人感提醒：缺少进行时手部或肢体微动作（如轻勾衣摆／袜口、拨发、对镜遮半脸、前倾撑扶等）")
    if not has_any(text, DYNAMIC_ANGLES):
        warns.append("机位压迫提醒：建议打破平拍居中，补充俯拍／仰拍、对镜、前景压近或坐跪卧姿态")
    if count_hits(text, COLORS) < 2:
        warns.append("色彩秩序提醒：建议明确环境底色、服装主色、点缀色与光源色温的搭配关系，避免画面发脏或廉价")
    if not has_any(text, TACTILE_CUES):
        warns.append("真实肉感提醒：建议补充织物紧绷微褶、袜口轻压、锁骨／唇面微光或自然皮肤纹理，去掉塑料假人感")
    survey_hits = sorted(set(m.group(0) for m in SURVEY_METRIC_RE.finditer(text)))
    if survey_hits:
        warns.append("测绘说明书提醒：建议删去厘米／度数等测绘词（" + "、".join(survey_hits) + "），改用直观机位词并把篇幅留给妆发气色、材质光泽与光色反差")
    return fails, warns


def lint_video(text):
    fails, warns = [], []
    terms = find_terms(text, VIDEO_HARD_BANNED_ZH, tuple(term for term in BANNED_EN if term not in VIDEO_STYLE_WARN_EN))
    check_style_terms(terms, fails, warns)
    soft_slow = find_terms(text, VIDEO_STYLE_WARN_ZH, VIDEO_STYLE_WARN_EN)
    if soft_slow:
        warns.append("发现节奏或运镜词（" + "、".join(soft_slow) + "）：核对是否符合本次指定拍法")
    phrases = [p for p in FAIL_PHRASES if p.lower() in text.lower()]
    if phrases:
        fails.append("不自包含或越界的身材写法：" + "、".join(phrases))
    arm_hits = front_selfie_arm_hits(text)
    if arm_hits:
        fails.append("前置自拍禁止描写伸入画面的长臂：" + "、".join(arm_hits))
    if "随手拍" not in text:
        warns.append("若本次采用随手拍风格，建议在提示词中写明")
    marks = [p for p in VIDEO_PLACEHOLDERS if re.search(p, text)]
    extra_brackets = [m for m in re.findall(r"【[^】]*】", text) if not is_allowed_video_bracket(m)]
    if marks or extra_brackets:
        fails.append("残留占位符或未替换模板标记：" + "、".join(extra_brackets or ["占位符"]))
    single_without_assets = re.search(r"【参考素材】\s*无[。.]?\s*(?=【内容】|$)", text)
    multi_without_assets = all(label in text for label in ("素材锁定", "场景：", "角色：", "道具："))
    if not (single_without_assets or multi_without_assets or re.search(r"@[^\s：:，,）)]+\.[A-Za-z0-9]+", text)):
        fails.append("缺少真实参考素材引用（如 @文件名.png）")
    # Support -, –, — (em-dash used by multi-shot-prompt), ~, 至, 到
    segments = re.findall(r"\d+(?:\.\d+)?\s*[—–\-~至到]\s*\d+(?:\.\d+)?\s*(?:秒|(?=[:：]))", text)
    if not segments:
        fails.append("缺少时间轴，例如 0–8秒 或 0–8：")
    lang, size, (low, high) = measure(text, "video")
    unit = "词" if lang == "en" else "字"
    if size < low * 0.75 or size > high * 1.3:
        fails.append(f"长度 {size}{unit}，远离视频建议范围 {low}–{high}{unit}")
    elif size < low or size > high:
        warns.append(f"长度 {size}{unit}，建议范围 {low}–{high}{unit}")
    if not has_any(text, CAMERA):
        fails.append("没有写手机拍摄视角（前置／对镜／随手拍等）")
    if not has_any(text, LIGHT):
        fails.append("没有交代现场光线或环境明暗")
    elif not has_any(text, DIRECTION):
        warns.append("建议补充光线来源方向或环境光性质（如侧光、顶光、逆光、户外自然光）")
    if not has_any(text, EYES):
        fails.append("没有写视线互动或无脸裁切说明（如直视镜头、wink、或不露整脸／裁切在下巴以下）")
    return fails, warns


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=("image", "video"), default="image", help="Check mode: image (default) or video")
    parser.add_argument("path", help="Prompt file, or - for stdin")
    args = parser.parse_args()
    text = sys.stdin.read() if args.path == "-" else open(args.path, encoding="utf-8").read()
    fails, warns = lint_video(text) if args.mode == "video" else lint_image(text)
    for item in fails:
        print("FAIL", item)
    for item in warns:
        print("WARN", item)
    if fails:
        target = "生成视频" if args.mode == "video" else "生图"
        print(f"结果：未通过。修改提示词后重新运行，通过前不要提交{target}。")
        sys.exit(1)
    guide = "references/video-method.md 第四节" if args.mode == "video" else "references/aesthetic-method.md 第六节"
    print(f"结果：机械检查通过。仍需完成 {guide} 的四项导演硬核对。")


if __name__ == "__main__":
    main()
