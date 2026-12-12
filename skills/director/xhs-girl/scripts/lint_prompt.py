"""Mechanical and director-plan pre-submit gate for xhs-girl image prompts. Exit 1 on any FAIL.

Run from the skill root:
    python3 scripts/lint_prompt.py prompt.txt
    python3 scripts/lint_prompt.py --strict --plan 设计卡.json P01.txt P02.txt P03.txt
    python3 scripts/lint_prompt.py - < prompt.txt

Passing single-file default mode catches mechanical errors; --strict and --plan enforce
full reference inspection (>=6 opened, 1 hero + >=2 support), non-duplicate hooks across a set,
verbatim design-to-prompt quotes, and high visual density.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "assets" / "reference-covers" / "manifest.json"

NEGATION_ZH = ("无", "不", "没有", "避免", "禁止", "不要", "拒绝", "零", "严禁", "绝无", "杜绝", "而非")
NEGATION_EN = ("no ", "zero ", "without ", "avoid ", "not ", "never ")

BANNED_ZH = ("奶油虚化", "慢门", "光轨", "拖影", "电影感", "大片感",
             "杰作", "8K", "8k", "影棚背景")
AI_WALLPAPER_ZH = ("柔光光晕", "发丝轮廓光", "黄金时刻", "粉橘晚霞")
FLASH_NIGHT_MARKS = ("直闪", "闪光", "暗底", "夜景", "压暗", "CCD", "卡片机", "胶片", "港风", "flash", "night", "dark background", "film")
BANNED_EN = ("8k", "masterpiece", "cinematic", "editorial photography", "atmospheric lighting",
             "f/1.4", "f1.4", "creamy bokeh", "bokeh", "light trails",
             "best quality", "award-winning")
CAMERA_CHOICES = {"慢门", "光轨", "拖影", "影棚背景", "奶油虚化", "f/1.4", "f1.4", "creamy bokeh", "bokeh", "light trails"}
FAIL_PHRASES = ("同上", "其余同上", "保持前一张", "保持原身材比例", "原身材比例", "same as above",
                "original body proportions", "same body proportions")
LONG_ARM_PHRASES = ("手臂高举", "高举手机", "前臂伸向画", "手臂伸向画")
FRONT_SELFIE = re.compile(r"前置[^。；\n]{0,8}自拍|自拍[^。；\n]{0,8}前置|front(?:-facing)? camera selfie", re.IGNORECASE)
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
EYES = ("眼", "视线", "直视", "看向", "望向", "抬眼", "斜睨", "垂眸", "回眸",
        "遮半脸", "挡脸", "裁切在下巴", "不露整脸",
        "gaze", "eyes", "looking", "stare")
MATERIALS = (
    "蕾丝", "针织", "毛呢", "牛仔", "皮", "缎", "丝", "纱", "棉", "麻", "罗纹", "褶皱", "粗花呢",
    "毛绒", "金属", "银", "金", "珍珠", "格纹", "条纹", "亮片", "雪纺", "灯芯绒", "绒面", "提花", "水泥", "原木",
    "lace", "knit", "wool", "denim", "leather", "satin", "silk", "ribbed", "ruched", "plush", "metal", "silver",
)
ACTIONS_PROPS = (
    "拿着", "举着", "扶", "撑", "拎", "挎", "拨", "撩", "挽", "托", "比", "整理", "放进", "端着", "咬", "戴", "勾", "搭", "捏",
    "相机", "CCD", "DV", "咖啡", "杯", "包", "墨镜", "耳机", "手机", "挂件", "玩偶", "手表", "零食", "薯条", "书", "花", "美甲", "耳骨夹", "项链", "颈链", "发夹", "帽",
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
    window = text[max(0, start - 20):start].lower()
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


def lint(text, *, strict=False):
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
    if FRONT_SELFIE.search(text):
        arm_hits = [p for p in LONG_ARM_PHRASES if p in text and not negated(text, text.index(p), False)]
        if arm_hits:
            fails.append("前置自拍禁止描写伸入画面的假长臂：" + "、".join(arm_hits))
    marks = [p for p in PLACEHOLDERS if re.search(p, text)]
    if marks:
        fails.append("残留占位符或模板标记，请填成真实内容")
    lang, size, (low, high) = measure(text)
    unit = "词" if lang == "en" else "字"
    min_bound = low if strict else low * 0.8
    if size < min_bound or size > high * 1.3:
        fails.append(f"长度 {size}{unit}，未达硬门槛范围 {low}–{high}{unit}")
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
        msg = "空泛套话必须换成具体可见描写：" + "、".join(vague)
        (fails if strict else warns).append(msg)

    density_gaps = []
    if count_hits(text, MATERIALS) < 2:
        msg = "信息密度提醒：材质描写偏单薄，建议至少写出 2 种可见材质碰撞（如毛呢／针织／蕾丝／金属／皮质等）"
        warns.append(msg)
        density_gaps.append("异质材质<2")
    if not has_any(text, ACTIONS_PROPS):
        msg = "信息密度提醒：缺少正在发生的手部微动作或博主单品交互（如拿相机、拎包、整理发丝／衣襟、端饮品等）"
        warns.append(msg)
        density_gaps.append("缺微动作或配饰交互")
    if not has_any(text, FRAMING_DEPTH):
        msg = "信息密度提醒：构图与光学层次偏平，建议补充前景遮挡、侧身／俯仰机位、闪光光晕或细微颗粒"
        warns.append(msg)
        density_gaps.append("缺俯仰机位或前景光学层次")
    if count_hits(text, COLORS) < 2:
        msg = "色彩秩序提醒：色彩关系交代偏少，建议至少写清服装主色、点缀色与环境／光色的冷暖明暗搭配"
        warns.append(msg)
        density_gaps.append("色彩层次<2")

    if strict and len(density_gaps) >= 2:
        fails.append("严格模式拦截（画面信息密度马虎）：同时存在多项密度缺口 [" + "、".join(density_gaps) + "]，请对照主母版原图补齐穿法剪裁、配饰呼应与微动作")

    survey_hits = sorted(set(m.group(0) for m in SURVEY_METRIC_RE.finditer(text)))
    if survey_hits:
        msg = "测绘说明书提醒：删去厘米／度数等测绘词（" + "、".join(survey_hits) + "），改用直观机位词并把篇幅留给妆发气色、材质光泽与光色反差"
        (fails if strict else warns).append(msg)

    if not has_any(text, FLASH_NIGHT_MARKS):
        wallpaper_hits = [p for p in AI_WALLPAPER_ZH if p in text and not negated(text, text.index(p), False)]
        if wallpaper_hits:
            msg = "去AI壁纸提醒：非夜景直闪的日常原相机路线慎用壁纸词（" + "、".join(wallpaper_hits) + "），建议改为真实自然光与手机小底深景深"
            (fails if strict else warns).append(msg)
    return fails, warns


def _trigrams(text):
    cleaned = re.sub(r"\s+", "", text)
    if len(cleaned) < 3:
        return {cleaned}
    return {cleaned[i:i + 3] for i in range(len(cleaned) - 2)}


def check_set_diversity(named_texts):
    fails = []
    for i in range(len(named_texts)):
        for j in range(i + 1, len(named_texts)):
            name_a, text_a = named_texts[i]
            name_b, text_b = named_texts[j]
            tri_a, tri_b = _trigrams(text_a), _trigrams(text_b)
            union = len(tri_a | tri_b) or 1
            sim = len(tri_a & tri_b) / union
            if sim > 0.62:
                fails.append(
                    f"组内提示词高度雷同（{name_a} 与 {name_b} 重合度 {sim:.0%} > 62%）："
                    "禁止只改几个词凑组图，相邻两张必须在主视觉钩子、机位高低、景别裁切或肢体重心上变化至少 2 项"
                )
    return fails


def _load_valid_ref_ids():
    if not MANIFEST_PATH.is_file():
        return set()
    return {row["id"] for row in json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))}


def validate_plan(plan_path, named_texts, *, allow_fewer_refs=False):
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
    if not isinstance(opened, list) or not all(isinstance(x, str) and x.strip() for x in opened):
        fails.append("设计卡缺少 candidates_opened 列表（必须记录实际打开看过的库图编号）")
        opened_set = set()
    else:
        opened_clean = list(dict.fromkeys(x.strip() for x in opened))
        opened_set = set(opened_clean)
        min_opened = 1 if allow_fewer_refs else 6
        if len(opened_clean) < min_opened:
            fails.append(f"抽图与看图数量不够：candidates_opened 仅有 {len(opened_clean)} 张，新设计必须先用 draw_refs.py --group 抽满并亲眼打开至少 6 张候选原图")
        if valid_ids:
            unknown = sorted(opened_set - valid_ids)
            if unknown:
                fails.append("candidates_opened 含不存在的库图编号：" + "、".join(unknown))

    hero = str(plan.get("hero_ref", "")).strip()
    hero_soul = str(plan.get("hero_soul", "")).strip()
    if not hero:
        fails.append("设计卡缺少 hero_ref（必须选定 1 张主母版灵魂锚点，禁止 8 张平均拼贴）")
    elif valid_ids and hero not in valid_ids:
        fails.append(f"hero_ref {hero} 不在 xhs-girl 图库中")
    elif opened_set and hero not in opened_set:
        fails.append(f"hero_ref {hero} 未列入 candidates_opened（未亲眼打开的图不得选为主母版）")
    if len(hero_soul) < 20:
        fails.append("设计卡 hero_soul 过于敷衍（需至少 20 字写清主母版的光比×观看距离×核心钩子化学反应，不能只贴标签）")

    supports = plan.get("support_refs")
    min_supports = 0 if allow_fewer_refs else 2
    if not isinstance(supports, list) or len(supports) < min_supports:
        fails.append(f"设计卡 support_refs 数量不足（需至少 {min_supports} 张副参考补充穿法剪裁、微配饰呼应或进行时微动作）")
    else:
        seen_sup = set()
        for idx, item in enumerate(supports, 1):
            if not isinstance(item, dict):
                fails.append(f"support_refs[{idx}] 必须是包含 id 与 borrowed_micro_detail 的对象")
                continue
            sid = str(item.get("id", "")).strip()
            detail = str(item.get("borrowed_micro_detail", "")).strip()
            if not sid:
                fails.append(f"support_refs[{idx}] 缺少 id")
                continue
            if sid == hero or sid in seen_sup:
                fails.append(f"support_refs 存在与 hero_ref 重复或内部重复的图号：{sid}")
            seen_sup.add(sid)
            if valid_ids and sid not in valid_ids:
                fails.append(f"support_refs 图号不存在：{sid}")
            if opened_set and sid not in opened_set:
                fails.append(f"support_refs 图号 {sid} 未列入 candidates_opened")
            if len(detail) < 12:
                fails.append(f"support_refs[{sid}] 的 borrowed_micro_detail 过短（需写清具体穿法几何/配饰呼应/微动作，禁写空泛单品名）")

    for field, label, min_len in (
        ("vibe", "主导气质 vibe", 2),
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
            if len(angle) < 4:
                fails.append(f"shots[{idx}]（{pname}）缺少机位与景别 framing_angle")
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
        if fingerprint in seen:
            errors.append(f"请勿重复传入同一附件：{path.name}")
        seen.add(fingerprint)
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--strict", action="store_true",
                        help="Upgrade empty clichés, survey metrics, and multi-item density gaps to hard FAIL")
    parser.add_argument("--plan", default=None, metavar="PLAN_JSON",
                        help="Validate 设计卡.json (reference count, hero+support structure, distinct hooks, verbatim quotes)")
    parser.add_argument("--allow-fewer-refs", action="store_true",
                        help="Allow <6 candidates_opened when user explicitly locked a single reference for faithful remake")
    parser.add_argument("paths", nargs="+", help="One or more prompt files, or - for stdin")
    parser.add_argument("--mode", choices=("image", "video"), default="image")
    parser.add_argument("--attachment", action="append", default=[])
    args = parser.parse_args()

    strict_mode = args.strict or bool(args.plan)
    named_texts = []
    for path in args.paths:
        text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        named_texts.append((path, text))

    all_fails = check_attachments(args.attachment)
    for message in all_fails:
        print('FAIL [附件]', message)
    any_warns = False
    if strict_mode:
        from compile_prompt import strict_check
        errors = strict_check(args.plan, named_texts, args.mode, getattr(args, "draw", None), args.attachment) if args.plan else ["缺少会话设计卡 --plan"]
        for message in errors:
            print("FAIL [会话]", message)
        all_fails.extend(errors)

    if args.plan:
        plan_fails = validate_plan(args.plan, named_texts, allow_fewer_refs=args.allow_fewer_refs)
        for item in plan_fails:
            print("FAIL [设计卡闸门]", item)
        all_fails.extend(plan_fails)

    if args.mode == "image" and len(named_texts) >= 2:
        div_fails = check_set_diversity(named_texts)
        for item in div_fails:
            print("FAIL [组内差异]", item)
        all_fails.extend(div_fails)

    multi = len(named_texts) > 1
    for name, text in named_texts:
        if args.mode == "video":
            fails, warns = [], []
            if not re.search(r"\d+\s*[—–\-~至到]\s*\d+", text) or len(text.strip()) < 100:
                fails.append("视频须有完整时间轴和动作描述")
            if re.search(r"TODO|待填|\{\{", text):
                fails.append("视频仍有占位符")
        else:
            fails, warns = lint(text, strict=strict_mode)
        prefix = f"[{name}] " if multi else ""
        for item in fails:
            print(f"FAIL {prefix}{item}")
        for item in warns:
            print(f"WARN {prefix}{item}")
            any_warns = True
        all_fails.extend(fails)

    if all_fails:
        print("结果：未通过。修改设计卡或提示词后重新运行，通过前严禁提交生图。")
        sys.exit(1)
    mode_note = "（严格模式＋设计卡闭环校验通过）" if args.plan else "（严格模式通过）" if strict_mode else ""
    if not any_warns and strict_mode:
        print(f"结果：机械与导演质量闸门全部通过{mode_note}。可进入生图提交。")
    else:
        print(f"结果：机械检查通过{mode_note}。仍需确认画面核心钩子与光比已放在 Prompt 前段。")


if __name__ == "__main__":
    main()
