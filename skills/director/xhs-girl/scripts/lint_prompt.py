"""Mechanical pre-submit check for one image prompt. Exit 1 on any FAIL.

Run from the skill root:
    python3 scripts/lint_prompt.py prompt.txt
    python3 scripts/lint_prompt.py - < prompt.txt

This catches mechanical problems only. Passing does not mean the picture is beautiful;
the design and the four quoted checks in references/art-direction-polish.md still apply.
"""
import argparse
import re
import sys

NEGATION_ZH = ("无", "不", "没有", "避免", "禁止", "不要", "拒绝", "零")
NEGATION_EN = ("no ", "zero ", "without ", "avoid ", "not ", "never ")

BANNED_ZH = ("奶油虚化", "慢门", "光轨", "拖影", "电影感", "大片感",
             "杰作", "8K", "8k", "影棚背景")
AI_WALLPAPER_ZH = ("柔光光晕", "发丝轮廓光", "黄金时刻", "粉橘晚霞", "水光肌", "清透底妆")
FLASH_NIGHT_MARKS = ("直闪", "闪光", "暗底", "夜景", "压暗", "CCD", "卡片机", "胶片", "港风", "flash", "night", "dark background", "film")
BANNED_EN = ("8k", "masterpiece", "cinematic", "editorial photography", "atmospheric lighting",
             "f/1.4", "f1.4", "creamy bokeh", "bokeh", "light trails",
             "best quality", "award-winning")
CAMERA_CHOICES = {"慢门", "光轨", "拖影", "影棚背景", "奶油虚化", "f/1.4", "f1.4", "creamy bokeh", "bokeh", "light trails"}
FAIL_PHRASES = ("同上", "其余同上", "保持前一张", "保持原身材比例", "原身材比例", "same as above",
                "original body proportions", "same body proportions")
PLACEHOLDERS = (r"\{\{", r"\}\}", r"TODO", r"XXX", r"_{3,}", r"【[^】]*】", r"<[^>]*填[^>]*>")
VAGUE_ZH = ("精致妆容", "穿着漂亮", "氛围感", "高级感", "微笑看镜头", "表情平静", "面无表情", "美丽的", "完美身材")

CAMERA = ("手机", "前置", "后置", "主摄", "卡片机", "CCD", "相机", "镜头", "自拍", "对镜",
          "smartphone", "phone", "camera", "selfie", "compact")
BG_TREATMENT = (
    "景深", "无单反虚化", "无虚化", "不做背景虚化", "全清晰", "背景可辨", "清晰可辨", "自然减弱",
    "压暗", "暗背景", "黑背景", "纯黑", "暗底", "柔光", "朦胧", "光晕", "留白", "高反差", "硬影", "直闪", "闪光",
    "胶片", "颗粒", "CCD", "光斑", "剪影", "暗部",
    "depth of field", "deep focus", "in focus", "readable", "sharp background",
    "dark background", "flash", "high contrast", "soft glow", "negative space", "film", "grain",
)
LIGHT = ("光", "灯", "闪", "sun", "light", "flash", "lamp", "window")
DIRECTION = ("左", "右", "侧", "前", "后", "顶", "上方", "斜", "背光", "逆光", "正面", "直闪", "机顶",
             "日光灯", "日常照明", "日常光", "阴天", "散射光", "漫射光", "天光", "窗光", "光斑", "树影", "霓虹", "暖灯",
             "left", "right", "side", "front", "behind", "overhead", "above", "backlit", "direct flash", "fluorescent", "overcast", "window light", "dappled")
EYES = ("眼", "视线", "直视", "看向", "望向", "抬眼", "斜睨", "gaze", "eyes", "looking", "stare")
MATERIALS = (
    "蕾丝", "针织", "毛呢", "牛仔", "皮", "缎", "丝", "纱", "棉", "麻", "罗纹", "褶皱", "粗花呢",
    "毛绒", "金属", "银", "金", "珍珠", "格纹", "条纹", "亮片", "雪纺", "灯芯绒", "绒面", "提花", "水泥", "原木",
    "lace", "knit", "wool", "denim", "leather", "satin", "silk", "ribbed", "ruched", "plush", "metal", "silver",
)
ACTIONS_PROPS = (
    "拿着", "举着", "扶", "撑", "拎", "挎", "拨", "撩", "挽", "托", "比", "整理", "放进", "端着", "咬", "戴",
    "相机", "CCD", "DV", "咖啡", "杯", "包", "墨镜", "耳机", "手机", "挂件", "玩偶", "手表", "零食", "薯条", "书", "花", "美甲",
    "holding", "resting", "tucking", "touching", "camera", "bag", "sunglasses", "cup", "coffee", "phone", "watch", "plush",
)
FRAMING_DEPTH = (
    "前景", "俯拍", "仰拍", "斜", "侧身", "微倾", "对镜", "超广角", "广角", "0.5x", "裁切", "反光", "遮挡",
    "原相机", "深景深", "噪点", "光晕", "颗粒", "直闪", "侧光", "逆光", "坐", "靠", "蹲", "卧", "趴",
    "foreground", "high-angle", "low-angle", "mirror", "wide-angle", "reflection", "grain", "flash", "deep focus",
)
COLORS = (
    "黑", "白", "灰", "米", "奶", "棕", "咖", "红", "粉", "蓝", "绿", "黄", "紫", "金", "银", "杏", "卡其", "酒红", "藏青", "暖调", "冷调", "深色", "浅色",
    "black", "white", "gray", "grey", "cream", "beige", "brown", "red", "pink", "blue", "green", "yellow", "silver", "gold", "warm", "cool",
)
SURVEY_METRIC_RE = re.compile(
    r"(?:约|距[离镜人]?|离她)\s*[一二三四五六七八九十百半\d.]+\s*(?:厘米|公分|cm|米|度)|(?:左|右)倾几度|倾斜\s*[几\d]+\s*度",
    re.IGNORECASE,
)


def negated(text, start, english):
    window = text[max(0, start - 12):start].lower()
    clause = re.split(r"[。！？；.!?;\n]", window)[-1]
    marks = NEGATION_EN if english else NEGATION_ZH
    return any(mark in clause for mark in marks)


def find_banned(text):
    hits = []
    lower = text.lower()
    for term in BANNED_EN:
        for match in re.finditer(re.escape(term), lower):
            if not negated(lower, match.start(), True):
                hits.append(term)
                break
    for term in BANNED_ZH:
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


def measure(text):
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    words = len(re.findall(r"[A-Za-z][A-Za-z'\-/]*", text))
    if words > cjk / 2:
        return "en", words, (120, 420)
    return "zh", cjk + words, (220, 750)


def lint(text):
    fails, warns = [], []
    hits = find_banned(text)
    banned = [term for term in hits if term not in CAMERA_CHOICES]
    if banned:
        fails.append("禁用词或 AI 味写法未删除：" + "、".join(banned))
    camera = [term for term in hits if term in CAMERA_CHOICES]
    if camera:
        warns.append("核对摄影效果是否为用户指定：" + "、".join(camera))
    phrases = [p for p in FAIL_PHRASES if p.lower() in text.lower()]
    if phrases:
        fails.append("不自包含或越界的身材写法：" + "、".join(phrases))
    marks = [p for p in PLACEHOLDERS if re.search(p, text)]
    if marks:
        fails.append("残留占位符或模板标记，请填成真实内容")
    lang, size, (low, high) = measure(text)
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
        warns.append("信息密度提醒：材质描写偏单薄，建议至少写出 2 种可见材质碰撞（如毛呢／针织／蕾丝／金属／皮质等）")
    if not has_any(text, ACTIONS_PROPS):
        warns.append("信息密度提醒：缺少正在发生的手部微动作或博主单品交互（如拿相机、拎包、整理发丝／衣襟、端饮品等）")
    if not has_any(text, FRAMING_DEPTH):
        warns.append("信息密度提醒：构图与光学层次偏平，建议补充前景遮挡、侧身／俯仰机位、闪光光晕或细微颗粒")
    if count_hits(text, COLORS) < 2:
        warns.append("色彩秩序提醒：色彩关系交代偏少，建议至少写清服装主色、点缀色与环境／光色的冷暖明暗搭配")
    survey_hits = sorted(set(m.group(0) for m in SURVEY_METRIC_RE.finditer(text)))
    if survey_hits:
        warns.append("测绘说明书提醒：建议删去厘米／度数等测绘词（" + "、".join(survey_hits) + "），改用直观机位词并把篇幅留给妆发气色、材质光泽与光色反差")
    if not has_any(text, FLASH_NIGHT_MARKS):
        wallpaper_hits = [p for p in AI_WALLPAPER_ZH if p in text and not negated(text, text.index(p), False)]
        if wallpaper_hits:
            warns.append("去AI壁纸提醒：非夜景直闪的日常原相机路线慎用精修词（" + "、".join(wallpaper_hits) + "），建议改为普通日常光与手机小底深景深")
    return fails, warns


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("path", help="Prompt file, or - for stdin")
    args = parser.parse_args()
    text = sys.stdin.read() if args.path == "-" else open(args.path, encoding="utf-8").read()
    fails, warns = lint(text)
    for item in fails:
        print("FAIL", item)
    for item in warns:
        print("WARN", item)
    if fails:
        print("结果：未通过。修改提示词后重新运行，通过前不要提交生图。")
        sys.exit(1)
    print("结果：机械检查通过。仍需完成 art-direction-polish.md 第五节的四项摘句核对。")


if __name__ == "__main__":
    main()
