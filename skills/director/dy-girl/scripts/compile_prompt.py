"""Local-only reference sessions. Compile complete image documents or original video timelines."""

import argparse
import hashlib
from difflib import SequenceMatcher
import json
from pathlib import Path
import random
import re
import secrets
import subprocess
import sys
import tempfile

import history_memory
import image_prompt

ROOT = Path(__file__).resolve().parents[1]
DY = ROOT.name == "dy-girl"
X = ROOT.name == "x-girl"
if DY:
    import pick_refs as selector
else:
    import draw_refs as selector

MANIFEST = next((ROOT / "assets").glob("*/manifest.json"))
ROLES = selector.GROUP_FACETS
SLOTS = ("opening", "pose", "wear", "styling", "expression", "light", "background")


def check(cond, message):
    if not cond:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding="utf-8"))


def create(p, data):
    with p.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def library():
    return {r["id"]: r for r in read(MANIFEST)}


def eligible(row, role):
    if DY:
        return all(selector.observation(row, k) for k in ROLES[role])
    return row["quality_tier"] == "S" or (
        row["visual"]["facets"][ROLES[role]]["evidence"] == "observed"
        and (not X or row["mode"] == "露点")
    )


def draw(folder, args):
    folder.mkdir(exist_ok=True, parents=True)
    session = folder / ".reference-session"
    check(not session.exists(), "已有会话，请沿用本次抽图回执")
    check(
        not any((folder / n).exists() for n in ("抽图.json", "观察.json", "设计卡.json")),
        "已有任务文件，禁止覆盖",
    )
    rows = library()
    rng = random.Random(args.seed)
    recent = (
        set(history_memory.recent_excluded_refs(last=args.avoid_recent)) if args.avoid_recent else set()
    )
    recent_vibes = (
        {
            v.casefold()
            for e in history_memory.recent_entries(limit=args.avoid_recent)
            for v in e.get("vibes", [])
        }
        if args.avoid_recent
        else set()
    )
    anchor = getattr(args, "anchor", None)
    if anchor:
        check(anchor in rows and anchor not in args.exclude, "主图不存在或已排除")
    selected = []
    for role in ROLES:
        # Six distinct contributions on Douyin. For the other libraries four
        # complete frames cover scene, expression, camera and key light.
        use_s = role in ("场景与环境", "场景参考", "表情参考", "构图参考", "光影参考")
        pool = [
            r
            for k, r in rows.items()
            if k not in selected
            and k not in args.exclude
            and (not anchor or (k == anchor) == (role == "动作姿态与机位构图"))
            and (DY and not use_s or (r["quality_tier"] == "S") == use_s)
            and eligible(r, role)
        ]
        check(pool, f"{role} 没有合格且不重复的候选，检查排除范围和图库")

        def score(r):
            return (
                r["id"] not in recent,
                selector.matches_editorial(r, args.vibe, args.hook, args.palette),
                selector.query_score(r, args.query.split()),
                not selector.has_overused_vibe(r, recent_vibes),
                rng.random(),
            )

        selected.append(max(pool, key=score)["id"])
    for rid in selected:
        src = ROOT / rows[rid]["file"]
        check(
            src.is_file() and digest(src.read_bytes()) == rows[rid]["visual"]["review"]["image_sha256"],
            f"缺少或已更改 {rid} 原图",
        )
    session.mkdir(mode=0o700)
    refs = []
    for role, rid in zip(ROLES, selected):
        src = ROOT / rows[rid]["file"]
        link = session / (rid + src.suffix)
        link.symlink_to(src)
        refs.append(dict(id=rid, role=role, file=str(link)))
    receipt = dict(
        session_token=secrets.token_hex(24),
        skill=ROOT.name,
        mode=args.mode,
        engine=args.engine,
        references=refs,
    )
    if args.mode == "image":
        receipt["version"] = getattr(args, "version", 9)
    create(folder / "抽图.json", receipt)
    create(
        session / "draw.json",
        dict(
            path=str(folder),
            manifest=digest(MANIFEST.read_bytes()),
            receipt=digest((folder / "抽图.json").read_bytes()),
        ),
    )
    notes = {"observations": dict.fromkeys(selected, "")}
    if args.mode == "image":
        notes["observations"] = {rid: dict.fromkeys(image_prompt.OBS_FIELDS, "") for rid in selected}
    create(folder / "观察.json", notes)
    return receipt


def verify_draw(folder):
    state = read(folder / ".reference-session/draw.json")
    check(
        state["path"] == str(folder)
        and state["manifest"] == digest(MANIFEST.read_bytes())
        and state["receipt"] == digest((folder / "抽图.json").read_bytes()),
        "抽图会话、图库或回执已改变",
    )
    receipt = read(folder / "抽图.json")
    rows = library()
    refs = receipt["references"]
    ids = [r["id"] for r in refs]
    check(
        receipt["skill"] == ROOT.name
        and len(set(ids)) == len(ROLES)
        and [r["role"] for r in refs] == list(ROLES),
        "会话不属于本包或缺图",
    )
    for ref in refs:
        row = rows[ref["id"]]
        src = ROOT / row["file"]
        check(
            Path(ref["file"]).resolve() == src.resolve()
            and digest(src.read_bytes()) == row["visual"]["review"]["image_sha256"],
            "参考原图不匹配",
        )
    return receipt, ids, rows


def unlock(folder):
    receipt, ids, rows = verify_draw(folder)
    notes = read(folder / "观察.json")
    check(set(notes) == {"observations"}, "观察文件只填 observations，全部维度都要贡献")
    obs = notes["observations"]
    check(set(obs) == set(ids), "观察记录必须与本次抽图完全一致")
    seen = set()
    for k in ids:
        val = image_prompt.observation(obs[k], k) if receipt["mode"] == "image" else obs[k]
        check(isinstance(val, str), f"{k} 缺少观察")
        detail = "".join(re.findall(r"[\u4e00-\u9fff]", val))
        check(
            len(detail) >= 12
            and len(set(detail)) >= 9
            and all(SequenceMatcher(None, detail, old).ratio() < 0.86 for old in seen)
            and not re.search("待填|占位|待观察|未看|未打开|待补", val),
            f"{k} 需独立写清可见细节和位置",
        )
        seen.add(detail)
    video = receipt["mode"] == "video"
    shot = dict(
        id="V01" if video else "P01",
        hook="",
        framing_angle="",
        quote_in_prompt="",
    )
    if video:
        shot["slots"] = dict.fromkeys(SLOTS, "")
    else:
        shot["action_json"] = image_prompt.schema()
    plan = dict(
        session_token=receipt["session_token"],
        unlock_token=secrets.token_hex(24),
        mode=receipt["mode"],
        engine=receipt["engine"],
        candidates_opened=ids,
        vibe="",
        palette_4layer="",
        lighting_recipe="",
        shots=[shot],
    )
    plan["contributions"] = [
        dict(id=i, role=role, observed=obs[i], quote_in_prompt="") for role, i in zip(ROLES, ids)
    ]
    if DY:
        if not video:
            plan["brief"] = image_prompt.new_brief()
            if receipt.get("version") == 9:
                plan["version"] = 9
                shot["frame"] = dict.fromkeys(image_prompt.FRAME, "")
                for candidate in plan["brief"]["候选"]:
                    candidate.update(展示范围="",主次关系="",覆盖方式="")
            shot["画面变化"] = {}
            shot["direction"] = dict.fromkeys(image_prompt.DIRECTION, "")
            shot["review"] = dict(dict.fromkeys(image_prompt.REVIEW, ""), 否决项=None)
            shot["retention"] = dict.fromkeys(ids, "")
            plan.update(shooting_mode="", profile_prompt="", reference_rules=[], identity_refs=None)
        plan["alluring_intent"] = ""
        pose_ref = next(
            ref["id"] for ref in receipt["references"] if ref["role"] == "动作姿态与机位构图"
        )
        shot["pose_camera"] = dict(ref=pose_ref, pose_quote="", camera_quote="")
    if X:
        plan["tier"] = ""
    result = {"craft_dna": {}}
    for role, k in zip(ROLES, ids):
        row = rows[k]
        dna = row["craft_dna"].copy()
        if not DY and row["quality_tier"] == "B":
            dna.pop("light_physics", None)
        result["craft_dna"][k] = {"role": role, "source": row["craft_source"], "details": dna}
    if DY and video:
        output = subprocess.check_output(
            [sys.executable, str(ROOT / "scripts/pick_video_plan.py"), "--refs", "0"]
        )
        result["motion"] = json.loads(output)["candid_video_plan_candidates"]
    if X:
        recent = [e.get("tier") for e in history_memory.recent_entries(limit=3)]
        result["suggested_tiers"] = [t for t in "发卖要" if t not in recent[:1]]
    check(not (folder / "设计卡.json").exists(), "禁止覆盖已有设计卡")
    create(
        folder / ".reference-session/unlock.json",
        dict(
            token=plan["unlock_token"],
            session=plan["session_token"],
            chosen=ids,
            observations=digest((folder / "观察.json").read_bytes()),
        ),
    )
    create(folder / "设计卡.json", plan)
    create(folder / ".reference-session/details.json", result)
    return result


def render_video(shot):
    slots = shot["slots"]
    check(set(slots) == set(SLOTS), "七槽不全或多出未知字段")
    for key in SLOTS:
        value = slots[key]
        check(
            isinstance(value, str)
            and len(re.sub(r"\s+", "", value)) >= 6
            and not re.search(r"待填|占位|TODO|待补", value),
            f"{key} 需写清画面",
        )
    wear = slots["wear"]
    check(
        re.search("扣|开|叠|敞|滑|卷|挽|系|松|斜|收|垂|掖|扎|翻|束|拉|贴|堆|落|搭|压", wear)
        and re.search("褶|边|肩|腰|口|领|弧|勒|缝|纹|紧绷|折痕|衣摆|袖", wear),
        "wear 需同时写穿法和受力边界，例如卷起袖口，肘弯堆起斜褶",
    )
    cues = re.findall(
        "发束|发丝|发尾|指甲|耳[钉环坠饰夹]|项链|发[夹带饰箍]|戒指|指环|手[链镯表]|腕[表带]|眼镜|腰带|领针|吊坠|美甲|甲面|唇|眼[影线尾]|腮红|眉|睫毛|雀斑|泪痣|丝巾|帽檐|胸针|鼻梁",
        slots["styling"],
    )
    check(len(set(cues)) >= 2, "styling 需两处不同妆面或配饰呼应")
    check(
        re.search("撑|靠|倚|支|坐|站|蹲|跪|躺|卧|踩|踏|重心|压|扶|抵|落脚|贴", slots["pose"]),
        "pose 需写清支点或重心",
    )
    check(
        re.search("视|看|望|眼|眸|目光|遮脸|被遮|出框|框外|裁|画外|下巴|不露脸", slots["expression"]),
        "expression 缺视线或裁切",
    )
    check(
        re.search("窗|左|右|顶|侧|正面|后方|斜|逆|直闪", slots["light"])
        and re.search("亮|暗|影|高光|反光|明暗", slots["light"]),
        "light 需光向与明暗落点",
    )
    text = "".join(slots[k].strip() for k in SLOTS)

    def units(s):
        return len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z][A-Za-z'\\/-]*", s))

    check(units(slots["background"]) >= 4, "背景需可读的空间锚点")
    check(100 * units(slots["background"]) <= 18 * units(text), "背景超过18%字数限额")
    if shot.get("video_prompt"):
        text = shot["video_prompt"]
        check(
            isinstance(text, str) and all(value.strip() in text for value in slots.values()),
            "视频原文必须兑现七槽原句",
        )
    check(re.search(r"\d+\s*[—–\-~至到]\s*\d+", text), "视频缺时间轴")
    return text


def validate_contributions(ids, contributions, texts, observations=None):
    """Require one source per role and an independent detail in every submitted prompt."""
    check(
        isinstance(ids, list)
        and len(ids) == len(ROLES)
        and all(isinstance(i, str) for i in ids)
        and len(set(ids)) == len(ids),
        f"逐图贡献：candidates_opened 须有 {len(ROLES)} 张不同原图",
    )
    check(
        isinstance(contributions, list) and len(contributions) == len(ids) and texts,
        f"逐图贡献：需按抽图顺序完整填写 {len(ids)} 条 contributions 和对应成片",
    )
    used = {key: [] for key in texts}
    for rid, role, row in zip(ids, ROLES, contributions):
        label = f"逐图贡献 {rid}（{role}）"
        check(
            isinstance(row, dict) and row.get("id") == rid and row.get("role") == role,
            f"{label} 与抽图编号或维度不匹配",
        )
        observed = row.get("observed")
        check(
            (isinstance(observed, str) and observed.strip() or
             isinstance(observed, dict) and image_prompt.observation(observed, rid))
            and (observations is None or observed == observations[rid]),
            f"{label} 的原图观察缺失或被替换",
        )
        quotes = row.get("quote_in_prompt")
        if isinstance(quotes, str):
            quotes = dict.fromkeys(texts, quotes)
        check(isinstance(quotes, dict) and set(quotes) == set(texts), f"{label} 须覆盖每个成片编号")
        for key, text in texts.items():
            quote = quotes[key]
            check(image_prompt.contains(text, quote), f"{label} 未在 {key} 兑现")
            detail = "".join(c for c in quote.casefold() if c.isalnum())
            check(len(detail) >= 6, f"{label} 在 {key} 的摘句至少六个有效字")
            check(
                not any(detail in prior or prior in detail for prior in used[key]),
                f"{label} 在 {key} 重复使用了其他图的摘句，请分别提炼不同细节",
            )
            used[key].append(detail)


def decision_digest(plan):
    if plan.get("version") == 9:
        return digest(json.dumps(plan, sort_keys=True, allow_nan=False).encode())
    decisions = {k: plan[k] for k in ("session_token", "brief", "vibe", "alluring_intent", "shooting_mode")}
    decisions["shots"] = [
        [s["id"], s["hook"], s["direction"], s.get("画面变化", {}), s["pose_camera"]["ref"]] for s in plan["shots"]
    ]
    return digest(json.dumps(decisions, sort_keys=True).encode())


def record_preflight(folder, plan):
    image_prompt.preflight(plan)
    if plan.get("version") == 9:
        for shot in plan["shots"]:
            image_prompt.render(plan, shot)
    checkpoint = folder / ".reference-session/preflight.sha256"
    check(not checkpoint.is_symlink(), "preflight 文件不能是链接")
    checkpoint.write_text(decision_digest(plan), encoding="ascii")


def build(folder, plan):
    receipt, ids, rows = verify_draw(folder)
    lock = read(folder / ".reference-session/unlock.json")
    check(
        plan.get("unlock_token") == lock["token"]
        and plan.get("session_token") == lock["session"] == receipt["session_token"],
        "unlock_token 与会话不匹配",
    )
    check(
        plan["candidates_opened"] == ids
        and plan["engine"] == receipt["engine"]
        and plan["mode"] == receipt["mode"],
        "抽图顺序、引擎或媒介被更改",
    )
    check(lock["observations"] == digest((folder / "观察.json").read_bytes()), "解锁后观察被改动")
    check(lock["chosen"] == ids, "旧会话没有解锁全部维度，不能用于新设计")
    obs = read(folder / "观察.json")["observations"]
    if plan["mode"] == "image":
        check(plan.get("version", 8) == receipt.get("version", 8), "设计卡版本不匹配")
        image_prompt.preflight(plan)
        if plan.get("version") == 9:
            checkpoint = folder / ".reference-session/preflight.sha256"
            check(checkpoint.is_file() and checkpoint.read_text() == decision_digest(plan),
                  "完整设计或动作卡已改变，请复核并重新 preflight")
    result = {}
    for n, shot in enumerate(plan["shots"], 1):
        key = ("P" if plan["mode"] == "image" else "V") + f"{n:02}"
        check(shot["id"] == key, f"按顺序填写镜号 {key}")
        if plan["mode"] == "image":
            result[key + ".md"] = image_prompt.render(plan, shot)
        else:
            result[key + ".txt"] = render_video(shot)
    evidence = ({shot["id"]: shot["action_json"] for shot in plan["shots"]}
                if plan["mode"] == "image" else {Path(k).stem: v for k, v in result.items()})
    validate_contributions(ids, plan.get("contributions"), evidence, obs)
    return result


def strict_check(plan_path, texts, mode, draw_path=None, attachments=()):
    try:
        p = Path(plan_path).resolve()
        plan = read(p)
        expected = build(p.parent, plan)
        check(plan["mode"] == mode, "媒介不匹配")
        if mode == "image":
            check(len(plan["reference_rules"]) == len(attachments), "参考图规则须与本次用户附件逐一对应")
        if DY:
            check(
                draw_path and Path(draw_path).resolve() == p.parent / "抽图.json", "须使用本轮抽图回执"
            )
        check(
            [(Path(n).name, t.strip()) for n, t in texts] == list(expected.items()),
            "提交文本与编译结果不一致",
        )
        return []
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        return [f"会话校验失败：{exc}"]


def compile_and_lint(folder, attachments):
    plan = read(folder / "设计卡.json")
    result = build(folder, plan)
    if plan["mode"] == "image":
        checkpoint = folder / ".reference-session/preflight.sha256"
        check(checkpoint.is_file() and checkpoint.read_text(encoding="ascii") == decision_digest(plan),
              "未预检或已更换创意，请重新执行 preflight")
    cmd = [
        sys.executable,
        str(ROOT / "scripts/lint_prompt.py"),
        "--strict",
        "--mode",
        plan["mode"],
        "--plan",
        str(folder / "设计卡.json"),
    ]
    if DY:
        cmd += ["--draw", str(folder / "抽图.json")]
    for path in attachments:
        cmd += ["--attachment", path]
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        paths = [Path(tmp) / k for k in result]
        for p in paths:
            p.write_text(result[p.name] + "\n", encoding="utf-8")
        run = subprocess.run(cmd + paths, capture_output=True, text=True)
        check(run.returncode == 0, run.stdout + run.stderr)
        for p in paths:
            dest = folder / p.name
            check(
                not dest.exists() or (not dest.is_symlink() and dest.read_bytes() == p.read_bytes()),
                f"已有不同内容的 {dest.name}，请保留旧版后再编译",
            )
        for p in paths:
            if not (folder / p.name).exists():
                p.replace(folder / p.name)
    report = {"files": list(result), "checks": run.stdout}
    if plan["mode"] == "image":
        report["trace"] = image_prompt.trace(plan)
        report["创意核对"] = {
            shot["id"]: image_prompt.verify_translation(plan, shot, shot["action_json"][image_prompt.ROOT_KEY])
            for shot in plan["shots"]
        }
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    d = sub.add_parser("draw")
    u = sub.add_parser("unlock")
    c = sub.add_parser("compile_and_lint")
    pre = sub.add_parser("preflight")
    pre.add_argument("--draft", action="store_true", help="先审构图，暂不签定成稿")
    swap = sub.add_parser("identity_diff")
    swap.add_argument("original", type=Path)
    swap.add_argument("replacement", type=Path)
    for command in (d, u, pre, c):
        command.add_argument("--session", type=Path, default=Path.cwd())
    d.add_argument("--blind", action="store_true", required=True)
    d.add_argument("--mode", choices=("image", "video"), default="image")
    d.add_argument("--engine", choices=("standard", "qwen") if X else ("standard",))
    d.add_argument("--anchor", help="指定本地动作与机位主图，仍须读满六张")
    d.add_argument("--seed", type=int)
    d.add_argument("--avoid-recent", type=int, default=3)
    d.add_argument("--exclude", nargs="*", default=[])
    d.add_argument("--query", default="")
    d.add_argument("--vibe", action="append", default=[])
    d.add_argument("--hook", action="append", default=[])
    d.add_argument("--palette", default="")
    c.add_argument("--attachment", action="append", default=[])
    args = parser.parse_args()
    try:
        if args.action == "identity_diff":
            changes = image_prompt.identity_only(read(args.original), read(args.replacement))
            print(json.dumps(changes, ensure_ascii=False, indent=2))
            return 0
        folder = args.session.resolve()
        if args.action == "draw":
            args.engine = args.engine or ("qwen" if X and args.mode == "image" else "standard")
            result = draw(folder, args)
        elif args.action == "unlock":
            result = unlock(folder)
        elif args.action == "preflight":
            plan = read(folder / "设计卡.json")
            receipt, ids, _ = verify_draw(folder)
            check(receipt["mode"] == plan["mode"] == "image" and plan["candidates_opened"] == ids,
                  "预检只用于本次图片设计")
            if args.draft:
                image_prompt.preflight(plan)
            else:
                record_preflight(folder, plan)
            result = {"设计记录": "完整，须另行判断创意是否成立", "选中方案": plan["brief"]["候选"][0],
                      "成稿短句": {s["id"]: image_prompt.intended_phrases(plan, s) for s in plan["shots"]}}
        else:
            result = compile_and_lint(folder, args.attachment)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        subprocess.CalledProcessError,
    ) as exc:
        print(f"FAIL 会话：{exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
