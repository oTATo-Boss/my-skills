"""Mechanical and director-plan pre-submit gate for dy-girl image or video prompts. Exit 1 on any FAIL.

Run from the skill root:
    python3 scripts/lint_prompt.py prompt.txt
    python3 scripts/lint_prompt.py --strict --draw 抽图.json --plan 设计卡.json P01.md P02.md P03.md
    python3 scripts/lint_prompt.py --mode video --strict --draw 抽图.json --plan 设计卡.json V01.txt
    python3 scripts/lint_prompt.py - < prompt.txt

Default single-file mode checks mechanical constraints; --strict and --plan enforce
six inspected references with six traceable contributions, alluring intent, distinct hooks,
verbatim quotes, and high tactile/material density.
"""
import argparse
import json
import hashlib
import image_prompt
from pathlib import Path
import re
import sys

from pick_refs import GROUP_FACETS

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "assets" / "references" / "manifest.json"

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
EYES = ("眼", "视线", "直视", "看向", "望向", "抬眼", "抬眸", "垂眸", "斜睨", "回眸",
        "不露整张脸", "不露整脸", "不露脸", "裁切在下颌", "裁切在下巴", "脖子以下", "锁骨以下", "遮半脸", "挡脸",
        "gaze", "eyes", "looking", "stare", "wink")
MATERIALS = (
    "蕾丝", "针织", "毛呢", "牛仔", "皮", "缎", "丝", "纱", "棉", "罗纹", "褶皱", "毛绒",
    "丝袜", "过膝袜", "白袜", "黑丝", "白丝", "网纱", "金属", "银", "金", "珍珠", "格纹",
    "lace", "knit", "leather", "satin", "silk", "stockings", "plush", "metal", "silver",
)
HOOK_SYMBOLS = (
    "发箍", "猫耳", "兔耳", "眼镜", "手机壳", "美甲", "耳饰", "耳圈", "耳骨夹", "锁骨链", "项链", "choker", "项圈",
    "袜口", "勒肉", "蝴蝶结", "挂件", "发夹", "墨镜", "耳机", "纹身", "拉链", "腰链",
    "headband", "glasses", "phone case", "nails", "necklace", "choker", "bow", "stocking",
)
MICRO_ACTIONS = (
    "勾", "扯", "拉", "撩", "拨", "按", "撑", "扶", "托", "捏", "搭", "拎", "举", "遮", "咬", "歪头", "前倾", "吐舌", "wink", "理", "转",
    "tugging", "resting", "leaning", "holding", "tilting", "covering", "touching",
)
DYNAMIC_ANGLES = (
    "平视", "平拍", "侧拍", "侧面", "俯拍", "仰拍", "高位", "低位", "对镜", "斜", "前景", "半遮", "超广角", "0.5x", "蹲", "跪", "卧", "趴", "交叠", "坐", "靠",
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
    return "zh", cjk + words, None


def lint_image(text, *, strict=False):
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
    if not has_any(text, CAMERA):
        fails.append("没有写谁在用什么拍（手机／卡片机／自拍／对镜等）")
    if not has_any(text, BG_TREATMENT):
        fails.append("没有写背景或光影处理方式（如暗底直闪压暗、柔光光晕、留白或景深等）")
    if not (has_any(text, LIGHT) and has_any(text, DIRECTION)):
        fails.append("没有写光源以及它从哪个方向照来")
    if not has_any(text, EYES + ("画外", "被遮", "不入画", "出框")):
        fails.append("补充眼神方向或说明裁切")
    vague = [p for p in VAGUE_ZH if p in text]
    if vague:
        msg = "空泛套话必须换成具体可见描写：" + "、".join(vague)
        (fails if strict else warns).append(msg)

    density_gaps = []
    if count_hits(text, MATERIALS) < 2:
        warns.append("信息密度提醒：材质对比偏少，建议至少写出 2 种异质材质碰撞（如针织／蕾丝／皮质／丝袜／金属配饰等）")
        density_gaps.append("异质材质<2")
    silhouette = has_any(text, ("肩线", "一字领", "斜带", "腰封", "收腰", "高领", "腰头", "露背", "硬肩", "领边"))
    performance = has_any(text, ("直视", "对视", "迎向", "撑", "转向", "望向", "盯住", "低视", "探近", "压向"))
    if not has_any(text, HOOK_SYMBOLS) and not (silhouette and performance):
        warns.append("请复看剪裁、表演或轮廓能否承载反差，无需为了检查添加配饰。")
    if not has_any(text, MICRO_ACTIONS):
        warns.append("活人感提醒：缺少进行时手部或肢体微动作（如轻勾衣摆／袜口、拨发、对镜遮半脸、前倾撑扶等）")
        density_gaps.append("缺差一点进行时微动作")
    if not has_any(text, DYNAMIC_ANGLES):
        warns.append("请明确同源参考中的机位、人物支点和取景范围")
        density_gaps.append("缺具体机位或支撑")
    if count_hits(text, COLORS) < 2:
        warns.append("色彩秩序提醒：建议明确环境底色、服装主色、点缀色与光源色温的搭配关系，避免画面发脏或廉价")
        density_gaps.append("色彩层次<2")
    if not has_any(text, TACTILE_CUES):
        warns.append("真实肉感提醒：建议补充织物紧绷微褶、袜口轻压、锁骨／唇面微光或自然皮肤纹理，去掉塑料假人感")
        density_gaps.append("缺真实织物受力或皮脂高光")

    if strict and len(density_gaps) >= 2:
        warns.append("按实际画框复核：同时存在多项密度缺口 [" + "、".join(density_gaps) + "]，请对照本轮参考图补齐衣物边界、真实支点、织物受力与人物表现")

    survey_hits = sorted(set(m.group(0) for m in SURVEY_METRIC_RE.finditer(text)))
    if survey_hits:
        msg = "测绘说明书提醒：删去厘米／度数等测绘词（" + "、".join(survey_hits) + "），改用直观机位词并把篇幅留给妆发气色、材质光泽与光色反差"
        (fails if strict else warns).append(msg)
    return fails, warns


def lint_video(text, *, strict=False):
    fails, warns = [], []
    terms = find_terms(text, VIDEO_HARD_BANNED_ZH, tuple(term for term in BANNED_EN if term not in VIDEO_STYLE_WARN_EN))
    check_style_terms(terms, fails, warns)
    soft_slow = find_terms(text, VIDEO_STYLE_WARN_ZH, VIDEO_STYLE_WARN_EN)
    if soft_slow:
        msg = "发现慢动作或匀速拖沓运镜词（" + "、".join(soft_slow) + "）：随手拍严禁慢镜头假感"
        (fails if strict else warns).append(msg)
    phrases = [p for p in FAIL_PHRASES if p.lower() in text.lower()]
    if phrases:
        fails.append("不自包含或越界的身材写法：" + "、".join(phrases))
    arm_hits = front_selfie_arm_hits(text)
    if arm_hits:
        fails.append("前置自拍禁止描写伸入画面的长臂：" + "、".join(arm_hits))
    if "随手拍" not in text:
        msg = "必须显式包含『随手拍』关键词锚定真实手机动态律动"
        (fails if strict else warns).append(msg)
    marks = [p for p in VIDEO_PLACEHOLDERS if re.search(p, text)]
    extra_brackets = [m for m in re.findall(r"【[^】]*】", text) if not is_allowed_video_bracket(m)]
    if marks or extra_brackets:
        fails.append("残留占位符或未替换模板标记：" + "、".join(extra_brackets or ["占位符"]))
    single_without_assets = re.search(r"【参考素材】\s*无[。.]?\s*(?=【内容】|$)", text)
    multi_without_assets = all(label in text for label in ("素材锁定", "场景：", "角色：", "道具："))
    if not (single_without_assets or multi_without_assets or re.search(r"@[^\s：:，,）)]+\.[A-Za-z0-9]+", text)):
        fails.append("缺少真实参考素材引用（如 @文件名.png）")
    segments = re.findall(r"\d+(?:\.\d+)?\s*[—–\-~至到]\s*\d+(?:\.\d+)?\s*(?:秒|(?=[:：]))", text)
    if not segments:
        fails.append("缺少时间轴，例如 0–8秒 或 0–8：")
    lang, size, (low, high) = measure(text, "video")
    unit = "词" if lang == "en" else "字"
    min_bound = low if strict else low * 0.75
    if size < min_bound or size > high * 1.3:
        fails.append(f"长度 {size}{unit}，未达视频硬门槛范围 {low}–{high}{unit}")
    elif size < low or size > high:
        warns.append(f"长度 {size}{unit}，建议范围 {low}–{high}{unit}")
    if not has_any(text, CAMERA):
        fails.append("没有写手机拍摄视角（前置／对镜／随手拍等）")
    if not has_any(text, LIGHT):
        fails.append("没有交代现场光线或环境明暗")
    elif not has_any(text, DIRECTION):
        (fails if strict else warns).append("需要补充光线来源方向或环境光性质（如侧光、顶光、门缝光、窗光）")
    if not has_any(text, EYES + ("画外", "被遮", "不入画", "出框", "框外")):
        fails.append("没有写视线互动或无脸裁切说明（如直视镜头、wink、或不露整脸／裁切在下巴以下）")
    if strict:
        video_gaps = []
        if count_hits(text, MATERIALS) < 2:
            video_gaps.append("可核对不同材质的受光")
        if not has_any(text, HOOK_SYMBOLS) and not has_any(text, TACTILE_CUES):
            video_gaps.append("可核对动作中的衣物受力")
        if video_gaps:
            warns.append("按画面范围复核：" + "、".join(video_gaps))
    return fails, warns


def _load_valid_ref_ids():
    if not MANIFEST_PATH.is_file():
        return set()
    return {row["id"] for row in json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))}


def validate_plan(plan_path, named_texts, *, allow_fewer_refs=False, draw_path=None):
    fails = []
    p = Path(plan_path)
    if not p.is_file():
        return [f"设计卡文件不存在：{plan_path}（必须先看图落盘 设计卡.json 再写提示词）"]
    try:
        plan = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"设计卡 JSON 解析失败：{exc}"]
    if not isinstance(plan, dict):
        return ["设计卡顶层必须是 JSON 对象"]

    valid_ids = _load_valid_ref_ids()
    opened = plan.get("candidates_opened")
    if not isinstance(opened, list) or not all(isinstance(r, str) and r in valid_ids for r in opened):
        return ["candidates_opened 应按抽图顺序记录本次看过的有效库图编号"]
    opened_set = set(opened)
    if len(opened) != len(opened_set) or (not allow_fewer_refs and len(opened) != len(GROUP_FACETS)):
        fails.append("candidates_opened：新创作必须打开六张不同的原图")
    contributions = plan.get("contributions")
    if not isinstance(contributions, list):
        fails.append("设计卡缺少 contributions 逐图贡献记录")
        contributions = []
    if not draw_path and not allow_fewer_refs:
        fails.append("新创作必须提供 --draw 本次抽图回执")
    if draw_path:
        try:
            draw = json.loads(Path(draw_path).read_text(encoding="utf-8"))
            group = draw.get("visual_reference_candidates", draw)
            rows = group["references"]
            if [row["id"] for row in rows] != opened:
                fails.append("candidates_opened 与本次抽图回执中的图号或顺序不一致")
            if not allow_fewer_refs and [row["role"] for row in rows] != list(GROUP_FACETS):
                fails.append("抽图回执未覆盖六个不同维度")
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            fails.append(f"无法读取抽图回执：{exc}")
    if allow_fewer_refs:
        # Legacy field checks for an explicitly requested faithful remake only.
        used = set()
        quotes = set()
        for row in contributions:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str) or row["id"] not in opened_set:
                fails.append("每个已看图号应有一条独立贡献记录")
                continue
            used.add(row["id"])
            observed, quote = row.get("observed"), row.get("quote_in_prompt")
            if not isinstance(observed, str) or not observed.strip():
                fails.append("缺少具体画面观察")
            if not isinstance(quote, str) or not quote.strip() or not any(quote in t for _, t in named_texts):
                fails.append("贡献未落入提交提示词")
            elif quote in quotes:
                fails.append("请分别摘出各图实际贡献的细节")
            else:
                quotes.add(quote)
        if used != opened_set or len(used) != len(contributions):
            fails.append("contributions 应逐一覆盖全部已看图号")
    else:
        from compile_prompt import validate_contributions
        try:
            validate_contributions(opened, contributions, {Path(n).stem: t for n, t in named_texts})
        except ValueError as exc:
            fails.append(str(exc))

    for field, label, min_len in (
        ("alluring_intent", "本组核心擦边目的 alluring_intent", 10),
        ("vibe", "主导人设 vibe", 2),
        ("palette_4layer", "四层色彩秩序 palette_4layer（环境底色×服装主色×点缀色×光源色温）", 10),
        ("lighting_recipe", "唯一物理光影配方 lighting_recipe", 4),
    ):
        val = plan.get(field)
        val_str = json.dumps(val, ensure_ascii=False) if isinstance(val, (dict, list)) else str(val or "").strip()
        if len(val_str) < min_len:
            fails.append(f"设计卡缺少或未写清 {label}")

    shots = plan.get("shots")
    if not isinstance(shots, list) or len(shots) != len(named_texts):
        fails.append(
            f"设计卡 shots 数量（{len(shots) if isinstance(shots, list) else 0}）与待检提示词文件数（{len(named_texts)}）不一致"
        )
    else:
        hooks = []
        for idx, (shot, (pname, ptext)) in enumerate(zip(shots, named_texts), 1):
            if not isinstance(shot, dict):
                fails.append(f"shots[{idx}] 必须是对象")
                continue
            hook = str(shot.get("hook", "")).strip()
            angle = str(shot.get("framing_angle", "")).strip()
            quote = str(shot.get("quote_in_prompt", "")).strip()
            if len(hook) < 2:
                fails.append(f"shots[{idx}]（{pname}）缺少主视觉钩子 hook")
            else:
                hooks.append(hook)
            pair = shot.get("pose_camera")
            if not allow_fewer_refs or pair is not None:
                pairs = pair if isinstance(pair, list) else [pair]
                if not pairs:
                    fails.append(f"{pname} 缺少同源动作与机位记录")
                for setup in pairs:
                    if not isinstance(setup, dict) or not isinstance(setup.get("ref"), str) or setup["ref"] not in opened_set:
                        fails.append(f"{pname} 的 pose_camera 必须为动作与机位指定同一张已看库图")
                        continue
                    if set(setup) - {"ref", "pose_quote", "camera_quote"}:
                        fails.append(f"{pname} 的同源拍摄关系只使用一个 ref 和两段原句")
                    for key in ("pose_quote", "camera_quote"):
                        phrase = setup.get(key)
                        if not isinstance(phrase, str) or not phrase.strip() or phrase not in ptext:
                            fails.append(f"{pname} 的 pose_camera.{key} 必须出现在本镜提示词中")
            if len(angle) < 4:
                fails.append(f"shots[{idx}]（{pname}）缺少 9:16 机位与安全区裁切 framing_angle")
            if len(quote) < 8:
                fails.append(f"shots[{idx}]（{pname}）缺少 quote_in_prompt（必须摘录至少 8 字已落入最终提示词的核心细节原句）")
            elif quote not in ptext:
                fails.append(f"shots[{idx}]（{pname}）的 quote_in_prompt 未在提示词原文中兑现：『{quote}』")
        if len(hooks) >= 2 and len(set(hooks)) < len(hooks):
            fails.append("同组多钩子接力失败：shots 中存在重复的 hook（" + "、".join(hooks) + "），每张必须分配不同主钩子")
    return fails


def check_attachments(paths):
    if not paths:
        return []
    hashes = set()
    for name in ("xhs-girl", "dy-girl", "x-girl"):
        for manifest in (ROOT.parent / name / "assets").glob("*/manifest.json"):
            records = json.loads(manifest.read_text(encoding="utf-8"))
            hashes.update(r["source_sha256"] for r in records)
            hashes.update(r["visual"]["review"]["image_sha256"] for r in records)
    errors = []
    seen = set()
    for arg in paths:
        path = Path(arg).expanduser().resolve()
        if not path.is_file():
            errors.append(f"附件不存在：{arg}")
            continue
        fingerprint = hashlib.sha256(path.read_bytes()).hexdigest()
        if path.is_relative_to(MANIFEST_PATH.parent) or fingerprint in hashes:
            errors.append(f"图库原图仅供本地分析，不能作为生成附件：{path.name}")
        else:
            from PIL import Image, ImageOps, UnidentifiedImageError
            try:
                with Image.open(path) as src:
                    small = ImageOps.exif_transpose(src).convert("L").resize((16, 16))
                    samples = (small.tobytes(), ImageOps.mirror(small).tobytes())
                for row in json.loads(MANIFEST_PATH.read_text(encoding="utf-8")):
                    target = bytes.fromhex(row["visual"]["review"]["luma16"])
                    if any(sum(abs(a-b) for a,b in zip(s,target)) <= 5 * len(target) for s in samples):
                        errors.append(f"附件近似图库 {row['id']}，停止提交并人工核对来源")
                        break
            except UnidentifiedImageError:
                if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
                    errors.append(f"图片附件无法读取：{path.name}")
        if fingerprint in seen:
            errors.append(f"请勿重复传入同一附件：{path.name}")
        seen.add(fingerprint)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=("image", "video"), default="image", help="Check mode: image (default) or video")
    parser.add_argument("--strict", action="store_true",
                        help="Upgrade clichés, survey metrics, slow-mo words, and multi-item density gaps to hard FAIL")
    parser.add_argument("--plan", default=None, metavar="PLAN_JSON",
                        help="Validate 设计卡.json (six reference contributions, paired pose and camera, alluring_intent, distinct hooks, verbatim quotes)")
    parser.add_argument("--allow-fewer-refs", action="store_true",
                        help="Legacy option. New designs always require every sampled facet.")
    parser.add_argument("--draw", metavar="DRAW_JSON", help="Compare the plan to the actual image or video draw receipt")
    parser.add_argument("--attachment", action="append", default=[], metavar="PATH",
                        help="Check each actual generation attachment against the local reference library")
    parser.add_argument("paths", nargs="+", help="One or more prompt files, or - for stdin")
    args = parser.parse_args()

    if args.draw and not args.plan:
        parser.error("--draw requires --plan")
    strict_mode = args.strict or bool(args.plan)
    named_texts = []
    for path in args.paths:
        text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        named_texts.append((path, text))

    all_fails = check_attachments(args.attachment)
    for message in all_fails:
        print("FAIL [附件]", message)
    any_warns = False
    if strict_mode:
        from compile_prompt import strict_check
        errors = strict_check(args.plan, named_texts, args.mode, getattr(args, "draw", None), args.attachment) if args.plan else ["缺少会话设计卡 --plan"]
        for message in errors:
            print("FAIL [会话]", message)
        all_fails.extend(errors)

    if args.plan:
        plan_fails = validate_plan(args.plan, named_texts, allow_fewer_refs=args.allow_fewer_refs, draw_path=args.draw)
        for item in plan_fails:
            print("FAIL [设计卡闸门]", item)
        all_fails.extend(plan_fails)

    if args.mode == "image":
        cards = []
        for name, text in named_texts:
            try:
                body = image_prompt.read_document(text)
                cards.append((name, body))
            except (ValueError, TypeError) as exc:
                print(f"FAIL [{name}] {exc}")
                all_fails.append(str(exc))
        for i, (name, body) in enumerate(cards):
            changes = image_prompt.visual_changes(body)
            for other, previous in cards[:i]:
                if sum(a != b for a, b in zip(changes, image_prompt.visual_changes(previous))) < 2:
                    message = f"{other} 与 {name} 动作、表情、镜头或裁切需至少两项有变化"
                    print("FAIL [组内差异]", message)
                    all_fails.append(message)
            if "第三人称拍摄规则" in dict(named_texts)[name] and "他拍" not in body["动态动作库"]["镜头语言"]["拍摄方式"]:
                print(f"WARN [{name}] 固定正文第 3 节保留他拍原文，请核对动作卡中本张实际拍法。")
                any_warns = True
        # Exclude Markdown, keys and negative constraints from the visual checks.
        named_texts = [(name, "。".join(image_prompt.values(body))) for name, body in cards]

    multi = len(named_texts) > 1
    for name, text in named_texts:
        fails, warns = lint_video(text, strict=strict_mode) if args.mode == "video" else lint_image(text, strict=strict_mode)
        prefix = f"[{name}] " if multi else ""
        for item in fails:
            print(f"FAIL {prefix}{item}")
        for item in warns:
            print(f"WARN {prefix}{item}")
            any_warns = True
        all_fails.extend(fails)

    if all_fails:
        target = "生成视频" if args.mode == "video" else "图片提示词"
        print(f"结果：未通过。修改设计卡或提示词后重新运行，通过前严禁提交{target}。")
        sys.exit(1)
    if args.mode == "image":
        print("结果：提示词机械检查通过。交付前仍须逐图核对迁移效果、审美和拍摄关系。")
        return
    guide = "references/video-method.md 第四节"
    mode_note = "（严格模式＋设计卡闭环通过）" if args.plan else "（严格模式通过）" if strict_mode else ""
    if not any_warns and strict_mode:
        print(f"结果：机械与导演质量闸门全部通过{mode_note}。仍须人工核对原图、附件和画面。")
    else:
        print(f"结果：机械检查通过{mode_note}。仍需对照 {guide} 确认前排权重与安全区兑现。")


if __name__ == "__main__":
    main()
