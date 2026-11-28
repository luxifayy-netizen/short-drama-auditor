#!/usr/bin/env python3
"""
AI Video Storyboard Prompt Validator (Seedance 2.5/2.0, Kling 3.0, Veo 3.1, Omni 1.2).
Zero external dependencies; Python 3 stdlib only.

Validates:
1. 4-Block Shell Completeness (CN & EN)
2. Exact Character Cap (Seedance 2.0 <= 2000 hard cap, model-specific caps)
3. Hollow Quality Tags (8k / masterpiece / cinematic ultra)
4. Literary / Unshootable Physics Violations
5. Timeline Integrity (starts at 0, non-overlapping, no gaps >1.0s, within model max duration)
6. Dialogue Duration Budget (estimated speech time <= total timeline duration)
7. Spatial & Anti-Hallucination Contract (person-count lock, blocking, guardrails)
8. Lip-Sync & Audio Policy Contradictions
9. Multi-Motion Camera Conflicts within a single shot
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


MODEL_LIMITS: dict[str, dict[str, Any]] = {
    "seedance25": {"max_sec": 30.0, "hard_char_cap": None, "warn_char_cap": 4500},
    "seedance20": {"max_sec": 15.0, "hard_char_cap": 2000, "warn_char_cap": 1950},
    "kling30": {"max_sec": 15.0, "hard_char_cap": None, "warn_char_cap": 2500},
    "veo31": {"max_sec": 8.0, "hard_char_cap": None, "warn_char_cap": 2200},
    "omni12": {"max_sec": 15.0, "hard_char_cap": None, "warn_char_cap": 2500},
}

HOLLOW_TAGS_RE = re.compile(
    r"\b(?:masterpiece|best\s+quality|ultra[- ]?realistic|hyper[- ]?realistic|"
    r"cinematic\s+ultra|trending\s+on\s+artstation|8k(?:\s+uhd)?|4k\s+ultra|"
    r"unreal\s+engine\s+5)\b|超级大片感|电影级画质拉满|绝美画质|极致清晰8K",
    re.IGNORECASE,
)

LITERARY_PHYSICS_PATTERNS: list[tuple[str, str]] = [
    (r"心如刀割|痛不欲生|悲痛欲绝", "文学虚写情绪（心如刀割/悲痛欲绝）"),
    (r"怒火中烧|气炸了肺|暴跳如雷", "文学虚写情绪（怒火中烧）"),
    (r"杀气腾腾|眼神冰冷如刀|眸光一寒", "文学虚写眼神（杀气腾腾/冰冷如刀）"),
    (r"五味杂陈|内心翻江倒海|百感交集", "不可拍心理活动"),
    (r"时间像河流|岁月如梭", "不可拍比喻修辞"),
    (r"帅气的奔跑|好看的转场|潇洒地转身", "主观空洞形容（帅气/好看）"),
    (r"嘴角勾起一抹冷笑|邪魅一笑", "AI 套话表情"),
    (r"\b(?:heartbroken\s+inside|filled\s+with\s+rage|felt\s+devastated|smirked\s+evilly|"
     r"eyes\s+flashed\s+with\s+fury|an?\s+intimidating\s+aura)\b", "Unshootable English literary prose"),
]

CAMERA_MOTIONS_CN = [
    ("推", r"(?:缓推|前推|推镜头|急推|慢推|推进)"),
    ("拉", r"(?:慢拉|后拉|拉镜头|拉远)"),
    ("横移", r"(?:横移|左移|右移|侧跟|跟拍)"),
    ("摇", r"(?:上摇|下摇|左摇|右摇|甩镜)"),
    ("环绕", r"(?:环绕|弧形绕|360度)"),
    ("俯拍", r"(?:俯拍|鸟瞰|航拍)"),
    ("变焦", r"(?:希区柯克|变焦拉伸)"),
]

CAMERA_MOTIONS_EN = [
    ("dolly_push", r"\b(?:dolly\s+in|push\s+in|slow\s+push)\b"),
    ("dolly_pull", r"\b(?:dolly\s+out|pull\s+back|pull\s+out)\b"),
    ("truck", r"\b(?:truck\s+left|truck\s+right|tracking\s+shot|pan\s+across)\b"),
    ("tilt", r"\b(?:tilt\s+up|tilt\s+down|whip\s+pan)\b"),
    ("orbit", r"\b(?:orbit|arc\s+around|360)\b"),
    ("dolly_zoom", r"\b(?:dolly\s+zoom|vertigo\s+effect)\b"),
]

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def detect_lang(text: str) -> str:
    return "cn" if len(CJK_RE.findall(text)) >= len(LATIN_WORD_RE.findall(text)) else "en"


def detect_model(text: str, requested: str, lang: str) -> str:
    if requested != "auto":
        return requested
    lower = text.lower()
    if "seedance 2.0" in lower or "seedance2.0" in lower:
        return "seedance20"
    if "veo" in lower or (lang == "en" and "[SHOT TIMELINE]" in text):
        return "veo31"
    if "kling" in lower or "可灵" in text:
        return "kling30"
    if "omni" in lower:
        return "omni12"
    return "seedance25"


def split_blocks(text: str, lang: str) -> dict[str, str]:
    """Extract the 4 standardized blocks if present."""
    if lang == "cn":
        names = ["基础设定", "氛围与画质", "声音", "画面内容"]
        pat = re.compile(r"【(基础设定|氛围与画质|声音|画面内容)】")
    else:
        names = ["SETUP", "LOOK & LIGHTING", "AUDIO", "SHOT TIMELINE"]
        pat = re.compile(r"\[(SETUP|LOOK & LIGHTING|AUDIO|SHOT TIMELINE)\]", re.IGNORECASE)

    matches = list(pat.finditer(text))
    blocks: dict[str, str] = {}
    for i, m in enumerate(matches):
        key = m.group(1) if lang == "cn" else m.group(1).upper()
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        blocks[key] = text[start:end].strip()
    blocks["_expected"] = names  # type: ignore[assignment]
    return blocks


def parse_timeline_spans(timeline_text: str, lang: str) -> list[dict[str, Any]]:
    """Extract primary shot time intervals (ignoring numbers inside quoted dialogue)."""
    spans: list[dict[str, Any]] = []
    for idx, line in enumerate(timeline_text.splitlines(), start=1):
        s = line.strip()
        if not s:
            continue
        # Remove quoted dialogue before searching for shot timestamps
        s_no_quotes = re.sub(r'[“"][^”"]*[”"]', "", s)
        # Match CN format: 分镜1丨标题丨0-3.5s丨...
        cn_m = re.match(
            r"^(?:分镜\s*\d+|镜\s*\d+|Shot\s*\d+)\s*[丨|]\s*[^丨|]+[丨|]\s*(\d+(?:\.\d+)?)\s*[-–~至]\s*(\d+(?:\.\d+)?)\s*(?:s|秒)",
            s_no_quotes,
            re.IGNORECASE,
        )
        if cn_m:
            spans.append(
                {
                    "line": idx,
                    "start": float(cn_m.group(1)),
                    "end": float(cn_m.group(2)),
                    "raw_line": s,
                    "no_quotes": s_no_quotes,
                }
            )
            continue

        # Match EN format: [0.0-3.5s] or 0-3.5s: or Shot 1 (0-3.5s)
        en_m = re.match(
            r"^(?:\[|\bShot\s*\d+\s*[\(\[]?|\b分镜\s*\d+\s*[:：]?\s*)?\s*(\d+(?:\.\d+)?)\s*[-–~]\s*(\d+(?:\.\d+)?)\s*(?:s|sec|秒)[\]\)]?\s*[:：|丨]?",
            s_no_quotes,
            re.IGNORECASE,
        )
        if en_m and (
            s_no_quotes.startswith("[")
            or s_no_quotes.lower().startswith("shot")
            or re.match(r"^\d+(?:\.\d+)?\s*[-–~]\s*\d+(?:\.\d+)?\s*(?:s|sec|秒)", s_no_quotes, re.I)
        ):
            spans.append(
                {
                    "line": idx,
                    "start": float(en_m.group(1)),
                    "end": float(en_m.group(2)),
                    "raw_line": s,
                    "no_quotes": s_no_quotes,
                }
            )
    return spans


def estimate_dialogue_seconds(text: str, blocks: dict[str, str], lang: str) -> tuple[int, float]:
    """Deduplicate quoted spoken lines (prefer AUDIO block) and estimate required seconds."""
    audio_block = blocks.get("声音" if lang == "cn" else "AUDIO", "")
    timeline_block = blocks.get("画面内容" if lang == "cn" else "SHOT TIMELINE", "")
    search_pool = audio_block if re.search(r'[“"][^”"]+[”"]', audio_block) else (audio_block + "\n" + timeline_block or text)

    raw_quotes = re.findall(r'[“"]([^”"\n]{1,300})[”"]', search_pool)
    seen: set[str] = set()
    unique_quotes: list[str] = []
    for q in raw_quotes:
        qn = q.strip()
        # Skip UI/prop button labels like "LOCK CARD" if clearly uppercase button text
        if len(qn) <= 1 or qn in seen:
            continue
        seen.add(qn)
        unique_quotes.append(qn)

    total_sec = 0.0
    for q in unique_quotes:
        if lang == "cn":
            cjk = len(CJK_RE.findall(q))
            total_sec += cjk / 4.5 + 0.5
        else:
            words = len(LATIN_WORD_RE.findall(q))
            total_sec += words / 2.5 + 0.45
    return len(unique_quotes), round(total_sec, 1)


def validate_prompt(
    text: str, model_arg: str = "auto", duration_override: float | None = None
) -> dict[str, Any]:
    lang = detect_lang(text)
    model = detect_model(text, model_arg, lang)
    limits = MODEL_LIMITS[model]
    char_len = len(text.strip())
    blocks = split_blocks(text, lang)
    expected_blocks: list[str] = blocks.pop("_expected")  # type: ignore[assignment]
    missing_blocks = [b for b in expected_blocks if b not in blocks]

    score = 100
    issues: list[str] = []
    hard_fail = False

    # 1. Shell completeness
    if missing_blocks:
        penalty = len(missing_blocks) * 10
        score -= penalty
        hard_fail = True
        issues.append(f"缺少标准四块外壳：{', '.join(missing_blocks)}（-{penalty}）")

    # 2. Exact character cap
    hard_cap = limits["hard_char_cap"]
    warn_cap = limits["warn_char_cap"]
    if hard_cap and char_len > hard_cap:
        score -= 22
        hard_fail = True
        issues.append(f"{model} 字符超硬上限：{char_len} > {hard_cap} 字符，将被静默截断（-22）")
    elif warn_cap and char_len > warn_cap:
        score -= 6
        issues.append(f"提示词偏长（{char_len} > 建议 {warn_cap} 字符），建议精炼冗余修饰（-6）")

    # 3. Hollow quality tags
    hollow_hits = [m.group(0) for m in HOLLOW_TAGS_RE.finditer(text)]
    if hollow_hits:
        penalty = min(18, len(hollow_hits) * 6)
        score -= penalty
        issues.append(f"命中 {len(hollow_hits)} 处空洞质量标签（{', '.join(hollow_hits[:4])}，-{penalty}）")

    # 4. Literary / unshootable physics clichés
    physics_hits: list[dict[str, str]] = []
    for regex, label in LITERARY_PHYSICS_PATTERNS:
        for m in re.finditer(regex, text, re.IGNORECASE):
            physics_hits.append({"matched": m.group(0), "label": label})
    if physics_hits:
        penalty = min(24, len(physics_hits) * 8)
        score -= penalty
        hard_fail = True
        issues.append(
            f"命中 {len(physics_hits)} 处不可拍文学虚写（{', '.join(h['matched'] for h in physics_hits[:3])}，-{penalty}）"
        )

    # 5. Timeline integrity & duration budget
    timeline_src = blocks.get("画面内容" if lang == "cn" else "SHOT TIMELINE", text)
    spans = parse_timeline_spans(timeline_src, lang)
    timeline_errors: list[str] = []
    total_timeline_sec = 0.0

    is_one_take = bool(re.search(r"(?:一镜到底|single\s+continuous\s+take|one-take)", text, re.IGNORECASE))
    if not spans and not is_one_take:
        score -= 14
        issues.append("未检测到分镜绝对秒数时间轴（如 0-3s / [0.0-3.5s]）（-14）")
    elif spans:
        if spans[0]["start"] > 0.05:
            timeline_errors.append(f"首镜未从 0s 开始（起于 {spans[0]['start']}s）")
        prev_end = spans[0]["start"]
        for sp in spans:
            if sp["end"] <= sp["start"]:
                timeline_errors.append(f"L{sp['line']} 时间倒流（{sp['start']}-{sp['end']}s）")
            if sp["start"] < prev_end - 0.05:
                timeline_errors.append(f"L{sp['line']} 时间轴重叠（{sp['start']}s < 前镜结束 {prev_end}s）")
            elif sp["start"] - prev_end > 1.0:
                timeline_errors.append(f"L{sp['line']} 前存在 {round(sp['start'] - prev_end, 1)}s 未编排空窗")
            prev_end = max(prev_end, sp["end"])
        total_timeline_sec = round(max(sp["end"] for sp in spans), 2)

        max_sec = duration_override or limits["max_sec"]
        if total_timeline_sec > max_sec + 0.1:
            timeline_errors.append(
                f"时间轴总长 {total_timeline_sec}s 超过 {model} 单段上限 {max_sec}s"
            )
            hard_fail = True

    if timeline_errors:
        penalty = min(24, len(timeline_errors) * 8)
        score -= penalty
        hard_fail = True
        issues.append(f"时间轴异常：{'；'.join(timeline_errors)}（-{penalty}）")

    # 6. Dialogue duration budget
    quote_count, est_speech_sec = estimate_dialogue_seconds(text, blocks, lang)
    effective_dur = total_timeline_sec or duration_override or 0.0
    if effective_dur > 0 and est_speech_sec > effective_dur + 0.5:
        score -= 14
        hard_fail = True
        issues.append(
            f"台词时长超载：估算朗读+气口需 ~{est_speech_sec}s，大于总时长 {effective_dur}s（-14）"
        )

    # 7. Spatial & anti-hallucination contract
    has_person_lock = bool(
        re.search(r"(?:恰好\s*\d+\s*人|仅\s*\d+\s*人|绝对无人|Exactly\s+\d+\s+(?:character|person|people)|0\s+people)", text, re.IGNORECASE)
    )
    has_blocking = bool(
        re.search(r"(?:站位|屏幕[左右]|画面[左中右]|Blocking|screen\s+(?:left|right))", text, re.IGNORECASE)
    )
    has_guard = bool(
        re.search(r"(?:禁止出现|禁止|Do\s+NOT|No\s+flashbacks|No\s+extra\s+people)", text, re.IGNORECASE)
    )
    missing_contract = []
    if not has_person_lock:
        missing_contract.append("人数锁定(恰好N人)")
    if not has_blocking:
        missing_contract.append("站位平面方位")
    if not has_guard:
        missing_contract.append("禁止出现防幻觉栏")
    if missing_contract:
        penalty = len(missing_contract) * 5
        score -= penalty
        issues.append(f"空间防幻觉契约缺失：{'、'.join(missing_contract)}（-{penalty}）")

    # 8. Lip-sync / voiceover contradiction & audio clutter
    has_vo = bool(re.search(r"(?:旁白|画外音|V\.O\.|Voiceover)", text, re.IGNORECASE))
    has_lips_closed = bool(
        re.search(r"(?:双唇闭合|嘴唇闭合|不张嘴|不念旁白|lips\s+(?:remain\s+)?closed)", text, re.IGNORECASE)
    )
    if has_vo and not has_lips_closed:
        score -= 10
        issues.append("包含旁白/画外音，但未锁定画面内人物“双唇闭合不念旁白”（-10）")

    no_bgm_mentions = len(re.findall(r"(?:不需要配乐|不要配乐|无配乐|No\s+background\s+(?:music|score))", text, re.IGNORECASE))
    if no_bgm_mentions > 2:
        score -= 4
        issues.append(f"“无配乐”同义重复 {no_bgm_mentions} 次，建议精简为标准两处声明（-4）")

    # 9. Multi-motion conflict per shot line
    motion_bank = CAMERA_MOTIONS_CN if lang == "cn" else CAMERA_MOTIONS_EN
    multi_motion_lines: list[int] = []
    for sp in spans:
        matched_cats = [name for name, rgx in motion_bank if re.search(rgx, sp["no_quotes"], re.IGNORECASE)]
        if len(matched_cats) >= 3:
            multi_motion_lines.append(sp["line"])
    if multi_motion_lines:
        penalty = min(16, len(multi_motion_lines) * 8)
        score -= penalty
        issues.append(
            f"第 {', '.join(map(str, multi_motion_lines))} 镜同时塞入 ≥3 种互相冲突的主运镜（建议每镜单一主运镜，-{penalty}）"
        )

    score = max(0, min(100, score))
    if score >= 88 and not hard_fail:
        status = "PASS"
    elif score >= 70 and not missing_blocks and not (hard_cap and char_len > hard_cap):
        status = "NEEDS_POLISH"
    else:
        status = "REWRITE_REQUIRED"

    return {
        "language": lang,
        "target_model": model,
        "score": score,
        "status": status,
        "hard_fail_triggered": hard_fail,
        "metrics": {
            "char_length": char_len,
            "hard_char_cap": hard_cap,
            "blocks_present": [b for b in expected_blocks if b in blocks],
            "missing_blocks": missing_blocks,
            "shot_count": len(spans),
            "timeline_total_sec": total_timeline_sec,
            "model_max_sec": limits["max_sec"],
            "dialogue_lines": quote_count,
            "est_speech_sec": est_speech_sec,
            "hollow_tag_count": len(hollow_hits),
            "physics_violation_count": len(physics_hits),
            "multi_motion_shot_count": len(multi_motion_lines),
        },
        "hollow_hits": hollow_hits,
        "physics_hits": physics_hits,
        "timeline_errors": timeline_errors,
        "issues": issues,
    }


def format_markdown(r: dict[str, Any]) -> str:
    m = r["metrics"]
    lines = [
        f"## AI 视频分镜提示词体检报告｜{r['score']}/100（{r['status']}）",
        "",
        f"- **目标模型 / 语言**：`{r['target_model']}` / `{r['language'].upper()}`",
        f"- **字符数**：`{m['char_length']}`"
        + (f"（硬上限 `{m['hard_char_cap']}`）" if m["hard_char_cap"] else ""),
        f"- **分镜数 / 时间轴总长**：`{m['shot_count']} 镜` / `{m['timeline_total_sec']}s`（模型常规上限 `{m['model_max_sec']}s`）",
        f"- **锁定台词数 / 估算朗读+气口**：`{m['dialogue_lines']} 句` / `~{m['est_speech_sec']}s`",
    ]
    if r["issues"]:
        lines.append("\n### 待修冲突")
        for it in r["issues"]:
            lines.append(f"- {it}")
    else:
        lines.append("\n- 全部结构、物理与时间预算校验通过，可直接喂给视频模型。")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate AI video storyboard prompts for structural & physical integrity.")
    parser.add_argument("file", nargs="?", default="-", help="Prompt file path (or '-' for stdin)")
    parser.add_argument(
        "--model",
        choices=["auto", "seedance25", "seedance20", "kling30", "veo31", "omni12"],
        default="auto",
        help="Target video model (default: auto)",
    )
    parser.add_argument("--duration", type=float, default=None, help="Override max allowed duration in seconds")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    args = parser.parse_args()

    text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    if not text.strip():
        print("Error: empty prompt input", file=sys.stderr)
        return 2

    report = validate_prompt(text, model_arg=args.model, duration_override=args.duration)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
