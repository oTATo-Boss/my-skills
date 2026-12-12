#!/usr/bin/env python3
"""Mechanical and director-plan pre-submit gate for x-girl image prompts. Exit 1 on any FAIL.

Run from the skill root:
    python3 scripts/lint_prompt.py prompt.txt
    python3 scripts/lint_prompt.py --strict --plan 设计卡.json P01.txt P02.txt
    python3 scripts/lint_prompt.py - < prompt.txt

Default single-file mode checks mechanical constraints; --strict and --plan enforce
>=6 inspected active references, 1 hero + >=2 support references, energy tier (发/卖/要),
distinct hooks across a set, verbatim quotes, and rich boundary/action density.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "assets" / "references" / "manifest.json"
VALID_TIERS = {"发", "卖", "要"}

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
LONG_ARM_PHRASES = ("手臂高举", "高举手机", "前臂伸向画", "手臂伸向画")
FRONT_SELFIE = re.compile(r"前置[^。；\n]{0,8}自拍|自拍[^。；\n]{0,8}前置|front(?:-facing)? camera selfie", re.IGNORECASE)
PLACEHOLDERS = (r"\{\{", r"\}\}", r"TODO", r"XXX", r"_{3,}", r"【[^】]*】", r"<[^>]*填[^>]*>")
VAGUE_ZH = ("精致妆容", "穿着漂亮", "氛围感", "高级感", "微笑看镜头", "美丽的", "完美身材")

CAMERA = (
    "手机", "前置", "后置", "主摄", "镜头", "自拍", "对镜", "第一人称", "架机", "固定机位", "他拍", "卡片机", "CCD",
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
    "针织", "毛绒", "金属", "银链", "珍珠", "蝴蝶结", "项圈", "皮", "褶皱", "袜口", "勒肉", "罗纹", "棉",
    "lace", "strap", "stockings", "sheer", "satin", "silk", "knit", "plush", "chain", "bow", "leather",
)
ACTION_MOTIVATION = (
    "掀", "提", "拉", "扯", "解", "褪", "滑落", "撑", "按", "跪", "趴", "仰卧", "半躺", "斜靠", "抬腿", "开腿", "勾", "扶", "轻拨", "夹", "坐", "蹲",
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


def lint(text, *, strict=False):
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
    if FRONT_SELFIE.search(text):
        arm_hits = find_terms(text, LONG_ARM_PHRASES)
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
        fails.append("没有写拍摄关系与设备（手机／前置／对镜／第一人称／架机等）")
    if not (has_any(text, LIGHT) and has_any(text, DIRECTION)):
        fails.append("没有写光源以及它从哪个方向照来")
    if not has_any(text, EYES_OR_CROP):
        fails.append("没有写视线落点或明确的切下巴／不露脸裁切说明")

    vague = [p for p in VAGUE_ZH if p in text]
    if vague:
        msg = "空泛套话必须换成具体可见描写：" + "、".join(vague)
        (fails if strict else warns).append(msg)

    density_gaps = []
    if count_hits(text, MATERIALS) < 2:
        warns.append("材质边界提醒：避免顺色发平，建议写出至少 2 种异质材质或肌肤×细带／蕾丝／丝袜／金属链边界")
        density_gaps.append("异质材质边界<2")
    if not has_any(text, ACTION_MOTIVATION):
        warns.append("动作动机提醒：缺少正在提／拉／解／撑或明确重心支撑的动作动机，易退化成静态摆拍")
        density_gaps.append("缺半开合动作或支点重心")
    if not has_any(text, INTIMATE_FRAMING):
        warns.append("视角侵略性提醒：建议压缩观看距离，明确极近贴脸、切下巴局部、俯仰拍、对镜或第一人称构图")
        density_gaps.append("缺极近侵入距离或俯仰裁切")
    if count_hits(text, COLORS) < 2:
        warns.append("色彩秩序提醒：建议写清底色、服饰主色、点缀色与光色的明暗对比，避免白床单配白衣顺色发平")
        density_gaps.append("色彩对比<2")

    if strict and len(density_gaps) >= 2:
        fails.append("严格模式拦截（画面细节马虎）：同时存在多项密度缺口 [" + "、".join(density_gaps) + "]，请对照主母版原图补齐细带丝袜勒肉边界、半开合动作与极近机位")

    survey_hits = sorted(set(m.group(0) for m in SURVEY_METRIC_RE.finditer(text)))
    if survey_hits:
        msg = "测绘说明书提醒：删去厘米／度数等测绘词（" + "、".join(survey_hits) + "），改用直观机位词并把篇幅留给妆发气色、材质光泽与光色反差"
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
                    "四宫格或组图必须有距离压迫或反差剥离递进，禁止只改几个词复读"
                )
    return fails


def _load_valid_ref_ids():
    if not MANIFEST_PATH.is_file():
        return set()
    return {
        row["id"] for row in json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if row.get("mode") == "露点" or row.get("quality_tier") == "S"
    }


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
        fails.append("设计卡缺少 candidates_opened 列表（必须记录实际打开看过的活动参考图编号）")
        opened_set = set()
    else:
        opened_clean = list(dict.fromkeys(x.strip() for x in opened))
        opened_set = set(opened_clean)
        min_opened = 1 if allow_fewer_refs else 6
        if len(opened_clean) < min_opened:
            fails.append(f"抽图与看图数量不够：candidates_opened 仅有 {len(opened_clean)} 张，新设计必须先用 draw_refs.py --group 抽满并亲眼打开至少 6 张活动原图")
        if valid_ids:
            unknown = sorted(opened_set - valid_ids)
            if unknown:
                fails.append("candidates_opened 含不存在或非活动池的图号：" + "、".join(unknown))

    hero = str(plan.get("hero_ref", "")).strip()
    hero_soul = str(plan.get("hero_soul", "")).strip()
    if not hero:
        fails.append("设计卡缺少 hero_ref（必须选定 1 张主母版灵魂锚点，禁止 8 张平均拼贴）")
    elif valid_ids and hero not in valid_ids:
        fails.append(f"hero_ref {hero} 不在 x-girl 活动图库中")
    elif opened_set and hero not in opened_set:
        fails.append(f"hero_ref {hero} 未列入 candidates_opened")
    if len(hero_soul) < 20:
        fails.append("设计卡 hero_soul 过于敷衍（需至少 20 字拆清主母版的极近侵入距离×物理光比×主动能量化学反应）")

    supports = plan.get("support_refs")
    min_supports = 0 if allow_fewer_refs else 2
    if not isinstance(supports, list) or len(supports) < min_supports:
        fails.append(f"设计卡 support_refs 数量不足（需至少 {min_supports} 张副参考补细带丝袜勒肉边界、半开合动作或原生手机指纹）")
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
                fails.append(f"support_refs 图号不存在或非活动池：{sid}")
            if opened_set and sid not in opened_set:
                fails.append(f"support_refs 图号 {sid} 未列入 candidates_opened")
            if len(detail) < 12:
                fails.append(f"support_refs[{sid}] 的 borrowed_micro_detail 过短（需写清具体材质勒肉边界、穿法半开合动作或视角细节）")

    tier = str(plan.get("tier", "")).strip()
    if tier not in VALID_TIERS:
        fails.append("设计卡 tier 必须明确为 发 / 卖 / 要 三档之一（按近期历史主动轮换，勿机械固定单一档位）")

    for field, label, min_len in (
        ("vibe", "主导垂类风格 vibe", 2),
        ("palette_4layer", "四层色彩秩序 palette_4layer（私密底色×服饰主色×细带/金属点缀×光源色温）", 10),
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
                fails.append(f"shots[{idx}]（{pname}）缺少极近机位与裁切 framing_angle")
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
                        help="Upgrade clichés, survey metrics, and multi-item density gaps to hard FAIL")
    parser.add_argument("--plan", default=None, metavar="PLAN_JSON",
                        help="Validate 设计卡.json (reference count, hero+support, tier, distinct hooks, verbatim quotes)")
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
        return 1
    mode_note = "（严格模式＋设计卡闭环通过）" if args.plan else "（严格模式通过）" if strict_mode else ""
    if not any_warns and strict_mode:
        print(f"结果：机械与导演质量闸门全部通过{mode_note}。可进入生图提交。")
    else:
        print(f"结果：机械检查通过{mode_note}。仍需确认半米内极近侵略视角、材质边界与主动尺度已在 Prompt 前段兑现。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
