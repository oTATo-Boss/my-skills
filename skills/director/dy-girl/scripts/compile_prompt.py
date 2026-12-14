"""Local-only reference sessions, anti-library-upload gate, and compact prompt compiler (v14.0.0)."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import secrets
import subprocess
import sys

import history_memory
import image_prompt
import reference_lock
import six_sources
import pick_refs as selector

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "assets" / "references" / "manifest.json"
ROLES = selector.GROUP_FACETS
SLOTS = ("opening", "pose", "wear", "styling", "expression", "light", "background")


def check(cond, message: str) -> None:
    if not cond:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def write_json(p: Path, data, *, overwrite: bool = False) -> None:
    mode = "w" if overwrite else "x"
    with p.open(mode, encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def library() -> dict:
    return {r["id"]: r for r in read_json(MANIFEST)}


def eligible(row: dict, role: str) -> bool:
    return all(selector.observation(row, k) for k in ROLES[role])


def luma16_hex(path: Path) -> str | None:
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        with Image.open(path) as im:
            g = im.convert("L").resize((16, 16), Image.Resampling.BILINEAR)
            return bytes(g.getdata()).hex()
    except Exception:
        return None


def luma_distance(a_hex: str, b_hex: str) -> float:
    a = bytes.fromhex(a_hex)
    b = bytes.fromhex(b_hex)
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def verify_attachments_not_library(attachments: list[str], rows: dict) -> None:
    if not attachments:
        return
    lib_paths = {(ROOT / r["file"]).resolve() for r in rows.values()}
    lib_hashes = {r["visual"]["review"]["image_sha256"]: rid for rid, r in rows.items()}
    lib_luma = {
        rid: r["visual"]["review"]["luma16"]
        for rid, r in rows.items()
        if r.get("visual", {}).get("review", {}).get("luma16")
    }
    for raw in attachments:
        p = Path(raw).expanduser().resolve()
        check(p.is_file(), f"附件不存在：{raw}")
        check(p not in lib_paths, f"严禁上传内置图库原图：{raw}")
        h = digest(p.read_bytes())
        check(h not in lib_hashes, f"附件与内置图库 {lib_hashes.get(h)} 完全相同，严禁上传库图：{raw}")
        fp = luma16_hex(p)
        if fp:
            for rid, ref_fp in lib_luma.items():
                if luma_distance(fp, ref_fp) < 8.0:
                    raise ValueError(f"附件与内置图库 {rid} 画面高度近似，严禁上传库图或其变体：{raw}")


def draw(folder: Path, args) -> dict:
    folder.mkdir(exist_ok=True, parents=True)
    session = folder / ".reference-session"
    check(not session.exists(), "已有会话，请沿用本次抽图回执或使用新任务目录")
    check(
        not any((folder / n).exists() for n in ("抽图.json", "赏析.json", "取舍.json", "观察.json", "设计卡.json")),
        "已有任务文件，禁止覆盖",
    )
    rows = library()
    rng = random.Random(args.seed)
    recent = (
        set(history_memory.recent_excluded_refs(last=args.avoid_recent))
        if args.avoid_recent
        else set()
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
        check(anchor in rows and anchor not in args.exclude, "动作机位参考编号不存在或已在排除列表")

    image = args.mode == "image"
    selected = list(getattr(args, "retain", []))
    check(image or not selected, "--retain 只用于图片")
    check(len(set(selected)) == len(selected) and all(k in rows and k not in args.exclude for k in selected),
          "保留编号重复、不存在或与排除列表冲突")
    if image and anchor and anchor not in selected:
        selected.append(anchor)
    check(len(selected) <= 6, "含指定动作在内最多保留六图")
    slots = [None] * (6 - len(selected)) if image else ROLES
    for role in slots:
        pool = [
            r
            for k, r in rows.items()
            if k not in selected
            and k not in args.exclude
            and (image or not anchor or (k == anchor) == (role == "动作姿态与机位构图"))
            and (image or eligible(r, role))
        ]
        if not pool:
            pool = [r for k, r in rows.items() if k not in selected and k not in args.exclude]
        check(pool, f"{role or '图片'} 没有可用候选，请检查排除范围和图库")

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
            f"图库原图缺失或已被修改：{rid}",
        )

    allowed = reference_lock.permissions(getattr(args, "change", []))
    check(not allowed or args.mode == "image", "--change 仅用于图片任务")
    session.mkdir(mode=0o700)
    token = secrets.token_hex(16)
    if image:
        rng.shuffle(selected)
    refs = [{"id": rid, "file": str((ROOT / rows[rid]["file"]).resolve())} for rid in selected]
    if not image:
        for ref, role in zip(refs, ROLES):
            ref["role"] = role
    receipt = {
        "version": 14 if image else 12,
        "anchor": anchor,
        "session_token": token,
        "mode": args.mode,
        "allowed_changes": allowed,
        "references": refs,
    }
    write_json(session / "draw.json", receipt)
    write_json(folder / "抽图.json", {
        "mode": args.mode, "references": refs, "allowed_changes": allowed,
        "next_step": ("先逐张看全幅和局部，写赏析.json，六张看完运行 compose 后才选取材。"
                      if args.mode == "image" else "按视频执行卡选择相容参考。"),
    })
    if image:
        write_json(folder / "赏析.json", {rid: dict.fromkeys(six_sources.READING, "") for rid in selected})
    else:
        write_json(folder / "观察.json", {
            "hero_refs": [], "observations": {},
            "wardrobe": {"mode": "", "sources": [], "seen": "", "decision": "", "keep": []},
        })
    return receipt


def verify_draw(folder: Path):
    receipt_path = folder / ".reference-session" / "draw.json"
    check(receipt_path.is_file(), "未找到抽图会话，请先运行 draw")
    receipt = read_json(receipt_path)
    ids = [r["id"] for r in receipt["references"]]
    return receipt, ids, library()


def compose(folder: Path, reject=()):
    receipt, ids, _ = verify_draw(folder)
    check(receipt["mode"] == "image", "compose 仅用于图片")
    path = folder / "赏析.json"
    check(path.is_file(), "旧图片请另开目录用 draw --retain 保留原六图，再逐张赏析")
    readings = read_json(path)
    six_sources.validate_readings(readings, ids)
    session = folder / ".reference-session"
    check(not (folder / "取舍.json").exists(), "取舍已记录，请在新目录补抽")
    check(not (folder / "观察.json").exists() and not (session / "readings.json").exists(),
          "已进入取舍阶段，保留现有观察记录")
    if reject:
        reasons = {}
        for rid, reason in reject:
            check(rid in ids and rid not in reasons, f"{rid} 不在本组六图中或重复排除")
            check(rid != receipt.get("anchor"), "保留指定动作机位图，请调整其他候选")
            reasons[rid] = image_prompt.require_text(reason, f"{rid} 冲突原因", 8)
        result = {"retain": [rid for rid in ids if rid not in reasons], "exclude": list(reasons),
                  "reasons": reasons, "next_step": "新目录 draw，按 retain 和 exclude 补抽，沿用用户条件"}
        write_json(folder / "取舍.json", result)
        return result
    notes = {
        "observations": {rid: dict(item, transfer="", role="", keep=[]) for rid, item in readings.items()},
        "fit": "",
        "reference": {"source": "", **dict.fromkeys(reference_lock.FRAME, "")},
        "wardrobe": {"mode": "原款", "sources": [], "seen": dict.fromkeys(reference_lock.CLOTHES, ""),
                     "decision": "", "keep": []},
        "changes": {key: ["", ""] for key in receipt["allowed_changes"]},
    }
    write_json(session / "readings.json", readings)
    write_json(folder / "观察.json", notes)
    return {"next_step": "对照全组选取材。相同方向可重复。冲突时保留相容图另抽。",
            "targets": list(six_sources.TARGETS), "anchor": receipt.get("anchor")}


def check_sources(folder, notes, receipt, ids):
    path = folder / ".reference-session" / "readings.json"
    check(path.is_file(), "请先完成六图赏析并运行 compose，旧图片用 draw --retain 在新目录重看")
    readings = read_json(path)
    check(readings == read_json(folder / "赏析.json"), "赏析已改变，请按新赏析重新分工")
    return six_sources.validate(notes, ids, readings, receipt.get("anchor"))


def validate_wardrobe(value, ids: list[str], rows: dict) -> dict:
    check(isinstance(value, dict), "观察.json 缺少 wardrobe，请按执行卡记录服装")
    mode = value.get("mode")
    check(mode in ("原款", "局部调整", "自主设计"), "wardrobe.mode 应为原款、局部调整或自主设计")
    sources = value.get("sources")
    check(isinstance(sources, list) and (sources or mode == "自主设计"), "wardrobe.sources 缺少服装来源")
    for source in sources:
        check(isinstance(source, str) and (
            source in ids
            or (source.startswith("指定:") and source[3:] in rows)
            or (source.startswith("用户:") and source[3:].strip() and not image_prompt.EMPTY_RE.search(source))
        ), f"wardrobe.sources 无效来源 {source!r}，本轮以外的用户指定库图用 指定:D编号")
    seen = value.get("seen")
    if isinstance(seen, dict):
        seen = "；".join(image_prompt.require_text(v, "wardrobe.seen") for v in seen.values())
    seen = image_prompt.require_text(seen, "wardrobe.seen", min_units=8)
    decision = image_prompt.require_text(value.get("decision"), "wardrobe.decision", min_units=6)
    keep = value.get("keep")
    check(isinstance(keep, list) and len(keep) >= 3, "wardrobe.keep 至少列出色款、材质工艺、结构或穿法三条识别短语")
    evidence = seen if mode == "原款" else seen + "。" + decision
    phrases = set()
    for item in keep:
        phrase = image_prompt.require_text(item, "wardrobe.keep", min_units=3)
        check(phrase in evidence, f"wardrobe.keep「{phrase}」缺少依据，原款须摘自 seen，其余可摘自 decision")
        check(phrase not in phrases, f"wardrobe.keep 重复短语「{phrase}」")
        phrases.add(phrase)
    return value


def check_outfit(shot: dict, wardrobe: dict, video: bool) -> None:
    if video:
        fields = [shot["slots"][k] for k in ("wear", "styling")]
    else:
        fields = shot["action_json"][image_prompt.ROOT_KEY]["造型与材质对比"].values()
    missing = [part for part in wardrobe["keep"] if not any(part.strip() in field for field in fields)]
    check(not missing, f"{shot['id']} 服装缺少保留细节：{'、'.join(missing)}。对照原图核实后补入造型正文")


def unlock(folder: Path) -> dict:
    receipt, ids, rows = verify_draw(folder)
    notes_path = folder / "观察.json"
    check(notes_path.is_file(), "缺少 观察.json")
    notes = read_json(notes_path)
    obs = notes.get("observations")
    wardrobe = validate_wardrobe(notes.get("wardrobe"), ids, rows)
    video = receipt["mode"] == "video"
    if video:
        check(isinstance(obs, dict) and obs, "观察.json 缺少 observations")
        hero_refs = notes.get("hero_refs") or list(obs.keys())
        check(isinstance(hero_refs, list) and 1 <= len(hero_refs) <= len(ids), "hero_refs 须至少选 1 张本轮抽图")
        for rid in hero_refs:
            check(rid in ids, f"hero_refs 中的 {rid} 不在本轮抽图中")
            check(rid in obs, f"缺少主图 {rid} 的观察记录")
        for rid, text in obs.items():
            check(rid in ids, f"observations 中的 {rid} 不在本轮抽图中")
            if isinstance(text, dict):
                text = "；".join(str(v) for v in text.values() if v)
            check(isinstance(text, str), f"{rid} 观察须为文本")
            zh = re.findall(r"[\u4e00-\u9fff]", text)
            check(
                len(zh) >= 10 and not image_prompt.EMPTY_RE.search(text),
                f"{rid} 观察需至少 10 个汉字，写清看到了什么以及为什么勾人",
            )

        binding = {"hero_refs": hero_refs}
        shot = {
            "id": "V01",
            "hook": "",
            "slots": dict.fromkeys(SLOTS, ""),
            "video_prompt": "",
        }
    else:
        roles = check_sources(folder, notes, receipt, ids)
        fields = reference_lock.bind(notes, rows, receipt.get("allowed_changes", {}))
        binding = {"fit": notes["fit"], "observations": obs, "reference": notes["reference"], "changes": notes.get("changes", {})}
        shot = {
            "id": "P01",
            "derivation": "",
            "hook": "",
            "action_json": image_prompt.schema(),
        }

        reference_lock.seed(shot["action_json"], fields)

    plan = {
        **binding,
        "version": 12 if video else 14,
        "session_token": receipt["session_token"],
        "unlock_token": secrets.token_hex(16),
        "mode": receipt["mode"],
        "candidates_opened": ids,
        "wardrobe": wardrobe,
        "alluring_intent": "",
        "shooting_mode": "手机随手拍" if video else reference_lock.camera_mode(fields["camera"]),
        "profile_prompt": "",
        "reference_rules": [],
        "shots": [shot],
    }
    if video:
        plan["observations"] = obs
    check(not (folder / "设计卡.json").exists(), "禁止覆盖已有 设计卡.json")
    write_json(
        folder / ".reference-session" / "unlock.json",
        {"token": plan["unlock_token"], "session": plan["session_token"],
         "wardrobe": wardrobe, **binding},
    )
    write_json(folder / "设计卡.json", plan)

    out = {"unlocked": True, "design_card": str(folder / "设计卡.json")}
    if not video:
        out["sources"] = roles
    else:
        out["hero_refs"] = hero_refs
        raw = subprocess.check_output(
            [sys.executable, str(ROOT / "scripts" / "pick_video_plan.py"), "--refs", "0"],
            text=True,
        )
        out["motion_candidates"] = json.loads(raw).get("candid_video_plan_candidates", [])
    return out


def render_video(shot: dict) -> str:
    slots = shot.get("slots")
    check(isinstance(slots, dict) and set(slots) == set(SLOTS), "视频七槽不全或多出未知字段")
    for key in SLOTS:
        image_prompt.require_text(slots[key], f"slots.{key}", min_units=6)
    text = shot.get("video_prompt") or "".join(slots[k].strip() for k in SLOTS)
    check(all(slots[k].strip() in text for k in SLOTS), "video_prompt 必须包含七槽全部内容")
    check(re.search(r"\d+\s*[—–\-~至到]\s*\d+", text), "视频缺少时间轴（如 0–4秒）")
    return text


def compile_and_lint(folder: Path, attachments: list[str], ratio: str) -> dict:
    receipt, ids, rows = verify_draw(folder)
    verify_attachments_not_library(attachments, rows)

    unlock_path = folder / ".reference-session" / "unlock.json"
    check(unlock_path.is_file(), "请先运行 unlock 解锁设计卡")
    unlock_rec = read_json(unlock_path)
    plan = read_json(folder / "设计卡.json")
    check(
        plan.get("session_token") == receipt["session_token"]
        and plan.get("unlock_token") == unlock_rec["token"],
        "设计卡与当前抽图会话不匹配",
    )
    image_prompt.require_text(plan.get("alluring_intent"), "alluring_intent", min_units=6)
    shots = plan.get("shots")
    check(isinstance(shots, list) and shots, "shots 不能为空")

    # Legacy video receipts may predate wardrobe tracking. Images always require a binding.
    wardrobe = unlock_rec.get("wardrobe")
    if wardrobe is not None:
        check(plan.get("wardrobe") == wardrobe, "设计卡 wardrobe 与解锁时不一致，请恢复原记录")
    pending: dict[Path, str] = {}
    check(plan.get("mode") == receipt["mode"], "禁止切换会话类型")
    video = receipt["mode"] == "video"
    if not video:
        check("reference" in unlock_rec and "observations" in unlock_rec and "fit" in unlock_rec and wardrobe is not None,
              "旧图片会话缺少 reference 或独立赏析，保留旧文件，按执行卡用原抽图重新解锁")
        for key in ("observations", "reference", "changes", "fit"):
            check(plan.get(key) == unlock_rec[key], f"{key} 与解锁记录不符")
        check_sources(folder, plan, receipt, ids)
        allowed = receipt.get("allowed_changes", {})
        fields = reference_lock.bind(plan, rows, allowed)
        expressions = set()
        contributions = {}
        check(plan.get("shooting_mode") == reference_lock.camera_mode(fields["camera"]),
              "shooting_mode 与首张观察拍法不一致")
    for idx, shot in enumerate(shots, 1):
        expected_id = f"{'V' if video else 'P'}{idx:02d}"
        check(shot.get("id") == expected_id, f"第 {idx} 项 id 须为 {expected_id}")
        image_prompt.require_text(shot.get("hook"), f"{expected_id}.hook", min_units=4)
        if video:
            content = render_video(shot)
            out_path = folder / f"{expected_id}.txt"
        else:
            body = image_prompt.validate_card(shot.get("action_json"))
            camera = body["拍摄与机位"]["自拍方式与物理"]
            method = reference_lock.camera_mode(camera)
            content = image_prompt.render(dict(plan, shooting_mode=method), shot, ratio=ratio)
            check(not re.search(r"(?<![a-zA-Z0-9])D\d{3,}(?!\d)", content),
                  f"{expected_id} 图库编号只留在本地")
            out_path = folder / f"{expected_id}.md"
        if wardrobe is not None:
            check_outfit(shot, wardrobe, video)
        if not video:
            reference_lock.check_shot(shot, fields, allowed)
            contributions[expected_id] = six_sources.check(shot, plan["observations"])
            face = body["姿态与神态"]
            expression = tuple(re.sub(r"\W+", "", face[k]) for k in ("眼神落点与冷艳掌控", "唇态与微情绪"))
            check(expression not in expressions, f"{expected_id} 神态与前图完全重复，核对眼神落点及眉眼、唇颊变化")
            expressions.add(expression)
        pending[out_path] = content

    for out_path, content in pending.items():
        out_path.write_text(content, encoding="utf-8")

    lint_cmd = [sys.executable, str(ROOT / "scripts" / "lint_prompt.py")]
    if video:
        lint_cmd += ["--mode", "video"]
    lint_cmd += [str(p) for p in pending]
    res = subprocess.run(lint_cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise ValueError(f"lint_prompt 校验未通过：\n{res.stdout}\n{res.stderr}".strip())

    if not video:
        prepare_review(folder, pending, plan, contributions)
    return {
        "ok": True,
        "mode": plan["mode"],
        "files": [str(p) for p in pending],
        "lint": res.stdout.strip(),
    }


def prepare_review(folder, pending, plan, contributions):
    """Preserve completed work on a repeat compile; invalidate reviews when inputs change."""
    path = folder / "验收.json"
    old = read_json(path) if path.exists() else {}
    checks = {}
    hashes = {}
    for prompt in pending:
        key = prompt.stem
        hashes[key] = digest(prompt.read_bytes())
        identity = {"reference": plan["reference"]["source"], "sources": plan["wardrobe"]["sources"],
                    "contributions": contributions[key],
                    "prompt_sha256": hashes[key]}
        previous = old.get(key, {})
        checks[key] = previous if all(previous.get(k) == v for k, v in identity.items()) else {
            **identity, "image": "", "camera": "", "pose": "", "wardrobe": "", "light": "",
            "checks": dict.fromkeys(contributions[key], ""), "status": "待看图"}
    write_json(path, checks, overwrite=True)
    write_json(folder / ".reference-session" / "compiled.json",
               {"prompts": hashes, "contributions": contributions}, overwrite=True)


def review(folder):
    """Validate the human comparison record; never infer a visual match from file metadata."""
    session = folder / ".reference-session"
    compiled = read_json(session / "compiled.json")
    hashes = compiled.get("prompts", compiled)
    lock = read_json(session / "unlock.json")
    checks = read_json(folder / "验收.json")
    check(hashes and set(checks) == set(hashes), "验收须覆盖全部成稿")
    results = {}
    images = set()
    for key, expected in hashes.items():
        row = checks[key]
        check(row.get("reference") == lock["reference"]["source"]
              and row.get("sources") == lock["wardrobe"]["sources"], f"{key} 验收来源不符")
        check(row.get("prompt_sha256") == expected == digest((folder / f"{key}.md").read_bytes()),
              f"{key} 成稿已改动，重新编译再核图")
        if "observations" in lock:
            sources = compiled["contributions"][key]
            check(row.get("contributions") == sources and set(row.get("checks", {})) == set(lock["observations"]),
                  f"{key} 六图验收来源不符")
            evidence = {image_prompt.require_text(row["checks"][rid], f"{key} {rid} 实图对照")
                        for rid in sources}
            check(len(evidence) == len(sources), f"{key} 六图请分别写实图证据")
        check(row.get("status") in ("通过", "偏离"), f"{key} 仍待看图")
        observations = {image_prompt.require_text(row.get(k), f"{key}.{k}")
                        for k in ("camera", "pose", "wardrobe", "light")}
        check(len(observations) == 4, f"{key} 各项须分别写明实图证据")
        path = folder / row["image"]
        check(path.is_file() and luma16_hex(path), f"{key} 缺少可读成图，请核对路径及 Pillow")
        image_hash = digest(path.read_bytes())
        check(image_hash not in images, f"{key} 重复使用同一张成图")
        images.add(image_hash)
        results[key] = {"status": row["status"], "image_sha256": image_hash}
    return {"ok": all(r["status"] == "通过" for r in results.values()), "review": results}


def main() -> int:
    parser = argparse.ArgumentParser(description="dy-girl v14.0.0 session & prompt compiler")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_draw = sub.add_parser("draw")
    p_draw.add_argument("--blind", action="store_true")
    p_draw.add_argument("--mode", choices=("image", "video"), default="image")
    p_draw.add_argument("--session", required=True, type=Path)
    p_draw.add_argument("--avoid-recent", type=int, default=3)
    p_draw.add_argument("--query", default="")
    p_draw.add_argument("--vibe", default="")
    p_draw.add_argument("--hook", default="")
    p_draw.add_argument("--palette", default="")
    p_draw.add_argument("--change", action="append", nargs=2, default=[], metavar=("FIELD", "QUOTE"),
                        help="图片仅按用户明确要求修改对应字段，逐项附原话")
    p_draw.add_argument("--anchor", default=None)
    p_draw.add_argument("--retain", nargs="+", default=[], help="保留相容图片编号，只补抽空位")
    p_draw.add_argument("--exclude", nargs="*", default=[])
    p_draw.add_argument("--seed", type=int, default=None)

    p_compose = sub.add_parser("compose")
    p_compose.add_argument("--session", required=True, type=Path)
    p_compose.add_argument("--reject", action="append", nargs=2, default=[], metavar=("ID", "REASON"),
                           help="组合不成立时记录冲突，返回保留和排除编号")
    p_unlock = sub.add_parser("unlock")
    p_unlock.add_argument("--session", required=True, type=Path)

    sub.add_parser("review").add_argument("--session", required=True, type=Path)
    p_comp = sub.add_parser("compile_and_lint")
    p_comp.add_argument("--session", required=True, type=Path)
    p_comp.add_argument("--attachment", action="append", default=[])
    p_comp.add_argument("--ratio", default="9:16")

    args = parser.parse_args()
    try:
        if args.cmd == "draw":
            res = draw(args.session, args)
        elif args.cmd == "compose":
            res = compose(args.session, args.reject)
        elif args.cmd == "unlock":
            res = unlock(args.session)
        elif args.cmd == "review":
            res = review(args.session)
        else:
            res = compile_and_lint(args.session, args.attachment, args.ratio)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 1 if res.get("ok") is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
