#!/usr/bin/env python3
"""Mechanical pre-submit check for x-girl image prompts. Exit 1 on any FAIL.

Run from the skill root:
    python3 scripts/lint_prompt.py prompt.txt
    python3 scripts/lint_prompt.py - < prompt.txt

This catches mechanical problems and flatness risks only. Passing does not replace
the director and review checks in references/finish-formulas.md and checklists/creative-review.md.
"""
import argparse
import re
import sys

NEGATION_ZH = ("无", "不", "没有", "避免", "禁止", "不要", "拒绝", "零", "严禁", "绝无", "杜绝", "而非")
NEGATION_EN = ("no ", "zero ", "without ", "avoid ", "not ", "never ")

BANNED_ZH = (
    "奶油虚化", "慢门", "光轨", "拖影", "电影感", "大片感",
    "杰作", "8K", "8k", "影棚背景", "暖黄壁灯", "旧酒店", "暗黄光", "惨淡顶光",
)
BANNED_EN = (
    "8k", "masterpiece", "cinematic", "editorial photography", "atmospheric lighting",
    "f/1.4", "f1.4", "creamy bokeh", "bokeh", "light trails",
    "best quality", "award-winning",
)
CAMERA_CHOICES = {"慢门", "光轨", "拖影", "影棚背景", "奶油虚化", "f/1.4", "f1.4", "creamy bokeh", "bokeh", "light trails"}
FAIL_PHRASES = (
    "同上", "其余同上", "保持前一张", "保持原身材比例", "原身材比例",
    "same as above", "original body proportions", "same body proportions",
)
PLACEHOLDERS = (r"\{\{", r"\}\}", r"TODO", r"XXX", r"_{3,}", r"【[^】]*】", r"<[^>]*填[^>]*>")
VAGUE_ZH = ("精致妆容", "穿着漂亮", "氛围感", "高级感", "微笑看镜头", "美丽的", "完美身材")

CAMERA = (
    "手机", "前置", "后置", "主摄", "镜头", "自拍", "对镜", "第一人称", "架机", "固定机位", "他拍",
    "smartphone", "phone", "camera", "selfie", "mirror", "pov",
)
LIGHT = ("光", "灯", "闪", "日", "阳", "窗", "亮", "暗", "sun", "light", "flash", "lamp", "window", "daylight")
DIRECTION = (
    "左", "右", "侧", "前", "后", "顶", "上方", "斜", "背光", "逆光", "正面", "直闪", "机顶", "窗", "自然", "反光",
    "百叶窗", "光斑", "霓虹", "紫光", "床头", "暖灯", "CCD", "胶片", "氛围灯",
    "left", "right", "side", "front", "behind", "overhead", "above", "backlit", "direct flash", "window", "natural", "dappled",
)
EYES_OR_CROP = (
    "眼", "视线", "直视", "看向", "望向", "抬眼", "抬眸", "垂眸", "斜睨", "回眸",
    "切下巴", "唇下", "不露脸", "不露整脸", "不露整张脸", "裁切在下颌", "裁切在下巴", "锁骨以下", "手机遮脸", "手机挡脸",
    "gaze", "eyes", "looking", "stare", "headless", "below chin", "cropped below",
)
MATERIALS = (
    "蕾丝", "绑带", "细带", "吊带袜", "白丝", "黑丝", "丝袜", "油亮", "透肉", "网纱", "薄纱", "缎", "丝",
    "针织", "毛绒", "金属", "银链", "珍珠", "蝴蝶结", "项圈", "皮", "褶皱", "袜口", "勒肉",
    "lace", "strap", "stockings", "sheer", "satin", "silk", "knit", "plush", "chain", "bow", "leather",
)
ACTION_MOTIVATION = (
    "掀", "提", "拉", "扯", "解", "褪", "滑落", "撑", "按", "跪", "趴", "仰卧", "半躺", "斜靠", "抬腿", "开腿", "勾", "扶", "轻拨", "夹",
    "lifting", "pulling", "resting", "leaning", "kneeling", "lying", "reclining", "tugging", "holding",
)
INTIMATE_FRAMING = (
    "极近", "贴脸", "俯拍", "仰拍", "局部", "特写", "切下巴", "唇下", "近拍", "近距", "第一人称", "对镜", "脚端", "夹框", "压近", "广角",
    "close-up", "close up", "intimate", "high-angle", "low-angle", "pov", "mirror", "cropped", "macro",
)
COLORS = (
    "黑", "白", "灰", "米", "奶", "棕", "咖", "红", "酒红", "粉", "蓝", "绿", "紫", "金", "银", "暗调", "冷白", "暖调", "深色", "浅色",
    "black", "white", "gray", "grey", "cream", "beige", "brown", "red", "burgundy", "pink", "blue", "purple", "silver", "gold", "warm", "cool",
)
SURVEY_METRIC_RE = re.compile(
    r"(?:约|距[离镜人]?|离她)\s*[一二三四五六七八九十百半\d.]+\s*(?:厘米|公分|cm|米|度)|(?:左|右)倾几度|倾斜\s*[几\d]+\s*度",
    re.IGNORECASE,
)


def negated(text, start, english):
    window = text[max(0, start - 24):start].lower()
    clause = re.split(r"[。！？；.!?;\n]", window)[-1]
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


def measure(text):
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    words = len(re.findall(r"[A-Za-z][A-Za-z'\-/]*", text))
    if words > cjk / 2:
        return "en", words, (120, 420)
    return "zh", cjk + words, (220, 750)


def lint(text):
    fails, warns = [], []
    hits = find_terms(text, BANNED_ZH, BANNED_EN)
    banned = [term for term in hits if term not in CAMERA_CHOICES]
    camera = [term for term in hits if term in CAMERA_CHOICES]
    if banned:
        fails.append("禁用词、AI 味或拉黑光源未删除：" + "、".join(banned))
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
        fails.append("没有写拍摄关系与设备（手机／前置／对镜／第一人称／架机等）")
    if not (has_any(text, LIGHT) and has_any(text, DIRECTION)):
        fails.append("没有写光源以及它从哪个方向照来")
    if not has_any(text, EYES_OR_CROP):
        fails.append("没有写视线落点或明确的切下巴／不露脸裁切说明")
    vague = [p for p in VAGUE_ZH if p in text]
    if vague:
        warns.append("空泛词需要换成具体可见描写：" + "、".join(vague))
    if count_hits(text, MATERIALS) < 2:
        warns.append("材质边界提醒：避免顺色发平，建议写出至少 2 种异质材质或肌肤×细带／蕾丝／丝袜／金属链边界")
    if not has_any(text, ACTION_MOTIVATION):
        warns.append("动作动机提醒：缺少正在提／拉／解／撑或明确重心支撑的动作动机，易退化成静态摆拍")
    if not has_any(text, INTIMATE_FRAMING):
        warns.append("视角侵略性提醒：建议压缩观看距离，明确极近贴脸、切下巴局部、俯仰拍、对镜或第一人称构图")
    if count_hits(text, COLORS) < 2:
        warns.append("色彩秩序提醒：建议写清底色、服饰主色、点缀色与光色的明暗对比，避免白床单配白衣顺色发平")
    survey_hits = sorted(set(m.group(0) for m in SURVEY_METRIC_RE.finditer(text)))
    if survey_hits:
        warns.append("测绘说明书提醒：建议删去厘米／度数等测绘词（" + "、".join(survey_hits) + "），改用直观机位词并把篇幅留给妆发气色、材质光泽与光色反差")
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
    print("结果：机械检查通过。仍需完成 references/finish-formulas.md 与 checklists/creative-review.md 的导演核对。")


if __name__ == "__main__":
    raise SystemExit(main())
