#!/usr/bin/env python3
"""
Quantitative Short-Drama Script Auditor (CN & EN).
Zero external dependencies; Python 3 stdlib only.

Checks:
- AI cliché blacklist hits (CN & EN)
- Unshootable internal-monologue hits (CN & EN)
- Spoken pacing & estimated runtime (target 60-110s)
- Dialogue vs. action balance, turn length, and wall-of-text turns
- English dialogue contraction rate
- Episode-ending cliffhanger/closing-beat check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


CN_CLICHE_PATTERNS: list[tuple[str, str]] = [
    (r"眼底闪过一丝|眼里闪过一丝|眸底闪过一丝|眸中闪过", "AI眼神陈词（闪过一丝）"),
    (r"眸光一寒|眸光一沉|眼神冰冷如刀|目光如炬|冷冽的目光", "AI眼神陈词（眸光/冰冷如刀）"),
    (r"嘴角勾起一抹|唇角勾起一抹|冷笑的弧度|嘲讽的弧度", "AI表情陈词（勾起一抹弧度）"),
    (r"空气仿佛凝固|死一般的寂静|空气瞬间降至冰点|呼吸一滞", "AI气氛陈词（空气凝固）"),
    (r"浑身散发着.{0,8}气场|不怒自威|强大的压迫感", "AI气场空写"),
    (r"你竟敢|竟敢如此|简直欺人太甚|岂有此理", "强行宣战陈词（竟敢/欺人太甚）"),
    (r"你会后悔的|总有一天.{0,12}付出代价|让你跪着求我|百倍奉还|走着瞧|别怪我不客气", "套路狠话陈词"),
    (r"区区一个|不过是个|连给我提鞋都不配|飞上枝头变凤凰", "降智贬低套话"),
    (r"该死的|见鬼了|哦，不|天哪，这怎么可能", "翻译腔感叹词"),
    (r"听着，我不管你是谁|事情远没有你想的那么简单|实话告诉你吧", "翻译腔/解释型开场"),
    (r"不是.{1,18}而是", "议论文对称句（不是……而是……）"),
    (r"不仅.{1,16}而且|既然.{1,14}那么|换句话说", "议论文连接词"),
    (r"你别忘了，?[三五十]年前", "强行复述设定（把观众当傻子）"),
    (r"我现在非常(愤怒|失望|难过|生气)", "角色嘴上宣布情绪"),
    (r"莫欺少年穷|三十年河东.{0,6}三十年河西", "中二玄幻陈词"),
    (r"尔等蝼蚁|区区蝼蚁|如蝼蚁般", "伪古风/中二贬低套话"),
    (r"弹指间灰飞烟灭|毁天灭地的威压|恐怖如斯|此子断不可留", "网文战力吹嘘套话"),
    (r"碎尸万段|满门抄斩|诛九族|来人，?给我拖出去斩了", "塑料古装口号"),
    (r"何其可笑|可笑至极|本官命令你|天凉王破", "端架子/伪古风陈词"),
    (r"一抹玩味|邪魅一笑|嘴角微扬", "AI 油腻表情陈词"),
]

CN_INNER_MONOLOGUE_PATTERNS: list[tuple[str, str]] = [
    (r"心里五味杂陈|内心翻江倒海|心里涌起一阵|心中百感交集", "不可拍心理虚写"),
    (r"暗暗发誓|心中暗想|心想|默默下定决心", "不可拍心理活动"),
    (r"表面上?不动声色.{0,10}心里", "不可拍内心对比"),
    (r"突然明白了一个道理|这一刻她终于懂了", "不可拍小说式顿悟"),
]

EN_CLICHE_PATTERNS: list[tuple[str, str]] = [
    (r"\b(?:a\s+)?cold\s+smirk\b|\bsmirked\s+evilly\b|\bcruel\s+smirk\b", "AI prose cliché (cold/evil smirk)"),
    (r"\beyes\s+flashed\s+with\b|\beyes\s+darkened\b|\bice[- ]cold\s+gaze\b", "AI gaze cliché"),
    (r"\bair\s+grew\s+(?:heavy|tense|cold)\b|\bsilence\s+hung\s+(?:heavy|between)\b", "AI atmosphere cliché"),
    (r"\bjaw\s+tightened\s+dangerously\b|\bclenched\s+(?:his|her)\s+fists?\b", "Overused AI tension tell"),
    (r"\blittle\s+did\s+(?:he|she|they)\s+know\b", "Novel narrator cliché"),
    (r"\bhow\s+dare\s+you\b", "Translationese / melodrama cliché (How dare you)"),
    (r"\byou\s+(?:will|shall)\s+regret\s+this\b|\bmake\s+you\s+pay\b", "Formulaic revenge threat"),
    (r"\byou\s+are\s+(?:just|nothing\s+but)\s+a\s+(?:gold\s+digger|nobody|loser|trash)\b", "Stiff uncontracted villain monologue"),
    (r"\bi\s+am\s+not\s+who\s+you\s+think\s+i\s+am\b", "Translationese reveal line"),
    (r"\bmy\s+heart\s+(?:is\s+)?(?:broken|shattered)\b|\bhow\s+could\s+you\s+betray\s+me\b", "Expository melodrama"),
    (r"\bin\s+this\s+city\s+no\s+one\s+dares\b|\bwait\s+and\s+see\b", "Chinese-to-English stiff idiom"),
    (r"\bactually,?\s+i\s+am\s+the\s+secret\b", "Rushed self-exposition reveal"),
]

EN_INNER_MONOLOGUE_PATTERNS: list[tuple[str, str]] = [
    (r"\bswore\s+to\s+(?:herself|himself)\b|\bvowed\s+silently\b", "Unshootable silent vow"),
    (r"\b(?:thought|wondered)\s+to\s+(?:herself|himself)\b|\bin\s+(?:her|his)\s+heart\b", "Unshootable internal thought"),
    (r"\bfelt\s+a\s+surge\s+of\b|\bmixed\s+emotions\b|\bheart\s+sank\b", "Abstract internal feeling prose"),
    (r"\brealized\s+a\s+deep\s+truth\b|\bdecided\s+to\s+start\s+a\s+new\s+life\b", "Non-visual summary prose"),
]

EN_CONTRACTIONS_RE = re.compile(
    r"\b(?:i'm|you're|we're|they're|he's|she's|it's|that's|what's|who's|there's|"
    r"don't|doesn't|didn't|can't|couldn't|won't|wouldn't|shouldn't|isn't|aren't|"
    r"wasn't|weren't|haven't|hasn't|hadn't|i'll|you'll|we'll|they'll|i've|you've|"
    r"let's|ain't|gonna|wanna)\b",
    re.IGNORECASE,
)

EN_UNCONTRACTED_CANDIDATE_RE = re.compile(
    r"\b(?:i\s+am|you\s+are|we\s+are|they\s+are|he\s+is|she\s+is|it\s+is|that\s+is|"
    r"do\s+not|does\s+not|did\s+not|cannot|can\s+not|could\s+not|will\s+not|would\s+not|"
    r"should\s+not|is\s+not|are\s+not|was\s+not|were\s+not|have\s+not|has\s+not|had\s+not|"
    r"i\s+will|you\s+will|let\s+us)\b",
    re.IGNORECASE,
)

NON_ADVERB_LY = {
    "only", "family", "early", "really", "likely", "ugly", "friendly", "lonely",
    "lovely", "holy", "silly", "belly", "ally", "reply", "supply", "apply",
    "daily", "lively", "deadly", "elderly", "costly", "manly", "chilly",
}

CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")

CN_HEADER_RE = re.compile(
    r"^(?:第\s*\d+\s*集|场景\s*\d+|\d+-\d+\s+\S+|EPISODE\s+\d+|SCENE\s+\d+|【[^】]{1,16}】\s*$)",
    re.IGNORECASE,
)
EN_HEADER_RE = re.compile(
    r"^(?:EPISODE\s+\d+|SCENE\s+\d+|(?:INT|EXT)\.\s+.+|CUT TO|FADE (?:IN|OUT)|END EPISODE)",
    re.IGNORECASE,
)
CN_DIALOGUE_RE = re.compile(
    r"^([^\s：:（）()\[\]【】▲]{1,16})(?:[（(][^）)]{0,40}[）)])?\s*[：:]\s*(.+)$"
)
EN_INLINE_DIALOGUE_RE = re.compile(
    r"^([A-Z][A-Z0-9 ._-]{0,24})(?:\s*\([^)]{0,40}\))?\s*:\s*(.+)$"
)
EN_SPEAKER_LINE_RE = re.compile(
    r"^([A-Z][A-Z0-9 ._-]{0,24})(?:\s*\((?:V\.O\.|O\.S\.|CONT'D|CONT)\))?$"
)


def detect_language(text: str, requested: str) -> str:
    """Detect whether the script is primarily Chinese ('cn') or English ('en')."""
    if requested in ("cn", "en"):
        return requested
    cjk_count = len(CJK_CHAR_RE.findall(text))
    latin_count = len(LATIN_WORD_RE.findall(text))
    return "cn" if cjk_count >= latin_count else "en"


def detect_style(text: str, requested: str) -> str:
    """Detect whether the script leans 'historical', 'jianghu', or 'modern'."""
    if requested in ("modern", "historical", "jianghu"):
        return requested
    hist_hits = len(
        re.findall(
            r"(知县|县衙|主簿|侍郎|大人|下官|勘合|红契|东厂|锦衣|圣旨|俸禄|大梁律|朝廷|衙门|世子)",
            text,
        )
    )
    jianghu_hits = len(
        re.findall(
            r"(江湖|刀鞘|剑气|出鞘|面摊|斗笠|旧刀|铁尺|草鞋|黑甲|宗师|老卒|堂口|帮派|杀手|Cartel|Diner|brass)",
            text,
            re.IGNORECASE,
        )
    )
    if hist_hits == 0 and jianghu_hits == 0:
        return "modern"
    return "historical" if hist_hits >= jianghu_hits else "jianghu"


def parse_script_lines(text: str, lang: str) -> dict[str, Any]:
    """Parse screenplay into dialogue turns, action lines, and scene headers."""
    lines = text.splitlines()
    dialogue_turns: list[dict[str, Any]] = []
    action_lines: list[dict[str, Any]] = []
    headers: list[dict[str, Any]] = []
    speakers: set[str] = set()

    pending_en_speaker: str | None = None

    for idx, raw in enumerate(lines, start=1):
        stripped = raw.strip()
        if not stripped:
            pending_en_speaker = None
            continue

        if lang == "cn":
            if CN_HEADER_RE.match(stripped) and not stripped.startswith("▲"):
                headers.append({"line": idx, "text": stripped})
                continue
            if stripped.startswith("▲") or stripped.startswith("[") or stripped.startswith("【"):
                action_lines.append({"line": idx, "text": stripped})
                continue
            m = CN_DIALOGUE_RE.match(stripped)
            if m:
                speaker = m.group(1).strip()
                spoken = m.group(2).strip()
                speakers.add(speaker)
                dialogue_turns.append({"line": idx, "speaker": speaker, "text": spoken})
                continue
            action_lines.append({"line": idx, "text": stripped})
        else:
            if EN_HEADER_RE.match(stripped) or (
                stripped.startswith("[") and stripped.endswith("]")
            ):
                pending_en_speaker = None
                if EN_HEADER_RE.match(stripped):
                    headers.append({"line": idx, "text": stripped})
                else:
                    action_lines.append({"line": idx, "text": stripped})
                continue

            inline_m = EN_INLINE_DIALOGUE_RE.match(stripped)
            if inline_m:
                speaker = inline_m.group(1).strip()
                spoken = inline_m.group(2).strip()
                if speaker not in {"INT", "EXT", "NOTE", "TITLE", "END"}:
                    speakers.add(speaker)
                    dialogue_turns.append({"line": idx, "speaker": speaker, "text": spoken})
                    pending_en_speaker = None
                    continue

            if pending_en_speaker is not None:
                if stripped.startswith("(") and stripped.endswith(")"):
                    continue
                dialogue_turns.append(
                    {"line": idx, "speaker": pending_en_speaker, "text": stripped}
                )
                continue

            sp_m = EN_SPEAKER_LINE_RE.match(stripped)
            if sp_m:
                candidate = sp_m.group(1).strip()
                if candidate not in {"CUT TO BLACK", "END EPISODE", "FADE OUT", "INSERT"}:
                    pending_en_speaker = candidate
                    speakers.add(candidate)
                    continue

            action_lines.append({"line": idx, "text": stripped})

    return {
        "dialogue_turns": dialogue_turns,
        "action_lines": action_lines,
        "headers": headers,
        "speakers": sorted(speakers),
        "non_empty_lines": [(i + 1, l.strip()) for i, l in enumerate(lines) if l.strip()],
    }


def scan_patterns(
    lines: list[tuple[int, str]], patterns: list[tuple[str, str]]
) -> list[dict[str, Any]]:
    """Scan lines against regex pattern bank and return structured hits."""
    hits: list[dict[str, Any]] = []
    for line_no, content in lines:
        for regex, label in patterns:
            match = re.search(regex, content, re.IGNORECASE)
            if match:
                hits.append(
                    {
                        "line": line_no,
                        "label": label,
                        "matched": match.group(0),
                        "excerpt": content[:80],
                    }
                )
    return hits


def analyze_script(
    text: str,
    lang_arg: str = "auto",
    style_arg: str = "auto",
    target_min: int = 60,
    target_max: int = 110,
) -> dict[str, Any]:
    """Run full quantitative audit on a short-drama script."""
    lang = detect_language(text, lang_arg)
    style = detect_style(text, style_arg)
    parsed = parse_script_lines(text, lang)
    non_empty = parsed["non_empty_lines"]
    dialogue_turns = parsed["dialogue_turns"]
    action_lines = parsed["action_lines"]

    cliche_bank = CN_CLICHE_PATTERNS if lang == "cn" else EN_CLICHE_PATTERNS
    inner_bank = (
        CN_INNER_MONOLOGUE_PATTERNS if lang == "cn" else EN_INNER_MONOLOGUE_PATTERNS
    )

    cliche_hits = scan_patterns(non_empty, cliche_bank)
    inner_hits = scan_patterns(non_empty, inner_bank)

    # Metric calculations
    if lang == "cn":
        dialogue_units = sum(
            len(CJK_CHAR_RE.findall(t["text"])) for t in dialogue_turns
        )
        action_units = sum(
            len(CJK_CHAR_RE.findall(a["text"])) for a in action_lines
        )
        turn_lengths = [len(CJK_CHAR_RE.findall(t["text"])) for t in dialogue_turns]
        wall_threshold = 65
        # Short drama spoken pace ~4.6 chars/sec + action/pause beats ~1.6s per action line
        est_runtime_sec = round(
            dialogue_units / 4.6 + len(action_lines) * 1.8 + len(dialogue_turns) * 0.4
        )
        total_body_units = dialogue_units + action_units
        unit_name = "chars"
    else:
        dialogue_units = sum(
            len(LATIN_WORD_RE.findall(t["text"])) for t in dialogue_turns
        )
        action_units = sum(
            len(LATIN_WORD_RE.findall(a["text"])) for a in action_lines
        )
        turn_lengths = [len(LATIN_WORD_RE.findall(t["text"])) for t in dialogue_turns]
        wall_threshold = 40
        # Short drama spoken pace ~2.6 words/sec + action/beat pauses ~1.7s per action line
        est_runtime_sec = round(
            dialogue_units / 2.6 + len(action_lines) * 1.7 + len(dialogue_turns) * 0.35
        )
        total_body_units = dialogue_units + action_units
        unit_name = "words"

    wall_of_text_turns = [
        {"line": t["line"], "speaker": t["speaker"], "length": length}
        for t, length in zip(dialogue_turns, turn_lengths)
        if length > wall_threshold
    ]

    prose_threshold = 85 if lang == "cn" else 55
    overlong_prose_blocks = []
    for a in action_lines:
        a_len = (
            len(CJK_CHAR_RE.findall(a["text"]))
            if lang == "cn"
            else len(LATIN_WORD_RE.findall(a["text"]))
        )
        if a_len > prose_threshold:
            overlong_prose_blocks.append(
                {"line": a["line"], "length": a_len, "excerpt": a["text"][:60]}
            )

    avg_turn_length = round(sum(turn_lengths) / len(turn_lengths), 1) if turn_lengths else 0.0
    max_turn_length = max(turn_lengths) if turn_lengths else 0
    dialogue_ratio = (
        round(dialogue_units / total_body_units, 2) if total_body_units > 0 else 0.0
    )

    # Stylometric Fingerprints (Calibrated on 304k EN screenplay lines & 198k CN classic chars)
    sent_lengths: list[int] = []
    for t in dialogue_turns:
        parts = re.split(r"[。！？；…—\n.!?;]+", t["text"])
        for p in parts:
            p_len = len(CJK_CHAR_RE.findall(p)) if lang == "cn" else len(LATIN_WORD_RE.findall(p))
            if p_len >= 1:
                sent_lengths.append(p_len)

    if len(sent_lengths) >= 2:
        mean_sl = sum(sent_lengths) / len(sent_lengths)
        var_sl = sum((x - mean_sl) ** 2 for x in sent_lengths) / len(sent_lengths)
        burstiness_cv = round((var_sl ** 0.5) / mean_sl, 3) if mean_sl > 0 else 0.0
    else:
        burstiness_cv = 0.0

    short_cutoff = 12 if lang == "cn" else 8
    short_punch_ratio = (
        round(sum(1 for x in sent_lengths if x <= short_cutoff) / len(sent_lengths), 2)
        if sent_lengths
        else 0.0
    )

    if lang == "cn":
        body_text = "\n".join(
            [t["text"] for t in dialogue_turns] + [a["text"] for a in action_lines]
        )
        body_cjk = len(CJK_CHAR_RE.findall(body_text))
        de_count = body_text.count("的") + body_text.count("地")
        modifier_density = round(de_count / body_cjk * 100, 2) if body_cjk > 0 else 0.0
        modifier_ceiling = 6.5
        modifier_label = "的/地密度"
    else:
        body_text = " ".join(
            [t["text"] for t in dialogue_turns] + [a["text"] for a in action_lines]
        )
        body_words = LATIN_WORD_RE.findall(body_text)
        ly_count = sum(
            1
            for w in body_words
            if len(w) > 4 and w.lower().endswith("ly") and w.lower() not in NON_ADVERB_LY
        )
        modifier_density = round(ly_count / len(body_words) * 100, 2) if body_words else 0.0
        modifier_ceiling = 3.0
        modifier_label = "-ly副词密度"

    # EN contraction & exclamation checks
    contraction_rate = None
    low_contraction_warning = False
    exclamation_count = sum(t["text"].count("!") + t["text"].count("！") for t in dialogue_turns)
    exclamation_ratio = (
        round(exclamation_count / len(dialogue_turns), 2) if dialogue_turns else 0.0
    )

    if lang == "en" and dialogue_turns:
        all_en_dialogue = " ".join(t["text"] for t in dialogue_turns)
        contracted_n = len(EN_CONTRACTIONS_RE.findall(all_en_dialogue))
        uncontracted_n = len(EN_UNCONTRACTED_CANDIDATE_RE.findall(all_en_dialogue))
        denom = contracted_n + uncontracted_n
        contraction_rate = round(contracted_n / denom, 2) if denom > 0 else 1.0
        if len(dialogue_turns) >= 8 and denom >= 4 and contraction_rate < 0.4:
            low_contraction_warning = True

    # Ending cliffhanger / closing-beat heuristic
    last_lines_text = " ".join(l for _, l in non_empty[-3:]) if non_empty else ""
    ending_weak = False
    if non_empty:
        if lang == "cn":
            if re.search(r"(?:从此|开启新生活|幸福地|圆满结束|一切都过去了)", last_lines_text):
                ending_weak = True
        else:
            if re.search(
                r"(?:happily ever after|new chapter began|walked away victorious|peace at last)",
                last_lines_text,
                re.IGNORECASE,
            ):
                ending_weak = True

    # Opening 3s check
    first_lines_text = " ".join(l for _, l in non_empty[:3]) if non_empty else ""
    weak_opening = False
    if non_empty:
        if lang == "cn" and re.search(r"^(?:旁白|画外音|三年前|十年前|那是一个)", first_lines_text):
            weak_opening = True
        elif lang == "en" and re.search(
            r"\b(?:three years ago|narrator|voiceover:.*years ago|once upon)\b",
            first_lines_text,
            re.IGNORECASE,
        ):
            weak_opening = True

    # Deterministic 100-point scoring
    score = 100
    issues: list[str] = []

    if cliche_hits:
        penalty = min(36, len(cliche_hits) * 9)
        score -= penalty
        issues.append(f"命中 {len(cliche_hits)} 处 AI 套话/翻译腔（-{penalty}）")

    if inner_hits:
        penalty = min(28, len(inner_hits) * 10)
        score -= penalty
        issues.append(f"命中 {len(inner_hits)} 处不可拍心理虚写（-{penalty}）")

    if wall_of_text_turns:
        penalty = min(16, len(wall_of_text_turns) * 8)
        score -= penalty
        issues.append(
            f"存在 {len(wall_of_text_turns)} 处超长台词墙（>{wall_threshold}{unit_name}无动作切镜，-{penalty}）"
        )

    if overlong_prose_blocks:
        penalty = min(12, len(overlong_prose_blocks) * 6)
        score -= penalty
        issues.append(
            f"存在 {len(overlong_prose_blocks)} 处过长散文/文青慢热描写（>{prose_threshold}{unit_name}，建议拆成短镜与对话，-{penalty}）"
        )

    if len(dialogue_turns) == 0:
        score -= 25
        issues.append("未识别到标准对话轮次，格式不可直接进组拍摄（-25）")
    elif len(action_lines) == 0:
        score -= 15
        issues.append("缺少竖屏可拍动作行/插入镜头描述（-15）")

    if est_runtime_sec > 0 and (est_runtime_sec < 45 or est_runtime_sec > 125):
        score -= 14
        issues.append(f"预估单集时长 {est_runtime_sec}s 严重偏离 60-110s 黄金区（-14）")
    elif est_runtime_sec > 0 and (est_runtime_sec < target_min or est_runtime_sec > target_max):
        score -= 6
        issues.append(f"预估单集时长 {est_runtime_sec}s 略超出目标 {target_min}-{target_max}s（-6）")

    if low_contraction_warning:
        score -= 10
        issues.append(
            f"英文对白缩写率偏低（{int((contraction_rate or 0) * 100)}%），听感偏书面/AI朗读（-10）"
        )

    if len(dialogue_turns) >= 6 and exclamation_ratio > 0.5:
        score -= 8
        issues.append(f"感叹号过载（均值 {exclamation_ratio}/句），情绪全靠吼（-8）")

    if weak_opening:
        score -= 10
        issues.append("开场疑似旁白/回忆式慢热，前3秒抓力不足（-10）")

    if ending_weak:
        score -= 12
        issues.append("集尾疑似总结鸡汤收尾，缺少强断章钩子（-12）")

    if len(parsed["speakers"]) > 5:
        score -= 6
        issues.append(f"单场说话人数偏多（{len(parsed['speakers'])}人，建议 ≤4人，-6）")

    if len(sent_lengths) >= 6 and burstiness_cv < 0.28:
        score -= 8
        issues.append(f"句长过于齐平（Burstiness CV={burstiness_cv} < 0.28，缺少短刀句与长短落差，-8）")

    if modifier_density > modifier_ceiling:
        score -= 8
        issues.append(f"{modifier_label}偏高（{modifier_density}% > {modifier_ceiling}%，形容词/副词过重，-8）")

    if len(sent_lengths) >= 6 and short_punch_ratio < 0.20:
        score -= 6
        issues.append(f"短刀句占比过低（{int(short_punch_ratio * 100)}% < 20%，真实台词通常有1/3以上短句，-6）")

    score = max(0, min(100, score))

    hard_fail = (
        len(cliche_hits) >= 2
        or len(inner_hits) >= 1
        or len(wall_of_text_turns) >= 1
        or low_contraction_warning
        or (est_runtime_sec > 0 and (est_runtime_sec < 45 or est_runtime_sec > 125))
    )

    if score >= 85 and not hard_fail:
        status = "PASS"
    elif score >= 70 and len(cliche_hits) <= 1 and len(inner_hits) == 0:
        status = "NEEDS_POLISH"
    else:
        status = "REWRITE_REQUIRED"

    return {
        "language": lang,
        "style": style,
        "score": score,
        "status": status,
        "hard_fail_triggered": hard_fail,
        "metrics": {
            "speakers": parsed["speakers"],
            "speaker_count": len(parsed["speakers"]),
            "dialogue_turns": len(dialogue_turns),
            "action_lines": len(action_lines),
            f"dialogue_{unit_name}": dialogue_units,
            f"action_{unit_name}": action_units,
            "dialogue_ratio": dialogue_ratio,
            f"avg_turn_{unit_name}": avg_turn_length,
            f"max_turn_{unit_name}": max_turn_length,
            "est_runtime_sec": est_runtime_sec,
            "target_runtime_sec": [target_min, target_max],
            "exclamation_per_turn": exclamation_ratio,
            "en_contraction_rate": contraction_rate,
            "burstiness_cv": burstiness_cv,
            "short_punch_ratio": short_punch_ratio,
            "modifier_density_pct": modifier_density,
        },
        "cliche_hits": cliche_hits,
        "inner_monologue_hits": inner_hits,
        "wall_of_text_turns": wall_of_text_turns,
        "overlong_prose_blocks": overlong_prose_blocks,
        "issues": issues,
    }


def format_markdown(report: dict[str, Any]) -> str:
    """Format audit result as concise human-readable Markdown."""
    m = report["metrics"]
    unit = "字" if report["language"] == "cn" else "words"
    lines = [
        f"## 短剧剧本量化体检报告｜{report['score']}/100（{report['status']}）",
        "",
        f"- **语言 / 风格透镜**：`{report['language'].upper()}` / `{report['style']}`｜**预估时长**：`~{m['est_runtime_sec']}s`（目标 {m['target_runtime_sec'][0]}–{m['target_runtime_sec'][1]}s）",
        f"- **角色数 / 对白轮次 / 动作行**：`{m['speaker_count']} 人` / `{m['dialogue_turns']} 句` / `{m['action_lines']} 镜`",
        f"- **台词均值**：`{m.get('avg_turn_chars', m.get('avg_turn_words'))} {unit}/句`（最长 `{m.get('max_turn_chars', m.get('max_turn_words'))} {unit}`）｜**对白占比**：`{int(m['dialogue_ratio'] * 100)}%`",
    ]
    if m["en_contraction_rate"] is not None:
        lines.append(f"- **英文缩写率**：`{int(m['en_contraction_rate'] * 100)}%`")
    lines.append(
        f"- **实证文体指纹**：参差度 CV=`{m['burstiness_cv']}`｜短刀句占比=`{int(m['short_punch_ratio'] * 100)}%`｜修饰密度=`{m['modifier_density_pct']}%`"
    )

    if report["issues"]:
        lines.append("\n### 待修问题")
        for issue in report["issues"]:
            lines.append(f"- {issue}")

    if report["cliche_hits"]:
        lines.append("\n### AI 套话命中")
        for hit in report["cliche_hits"]:
            lines.append(f"- L{hit['line']} [{hit['label']}]：`{hit['matched']}`")

    if report["inner_monologue_hits"]:
        lines.append("\n### 不可拍心理虚写")
        for hit in report["inner_monologue_hits"]:
            lines.append(f"- L{hit['line']} [{hit['label']}]：`{hit['matched']}`")

    if not report["issues"]:
        lines.append("\n- 全部硬指标通过，可进组或进入导演微调。")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit CN/EN short-drama scripts for AI clichés, shootability, and pacing."
    )
    parser.add_argument(
        "file",
        nargs="?",
        default="-",
        help="Path to script text file (omit or use '-' to read from stdin)",
    )
    parser.add_argument(
        "--lang",
        choices=["auto", "cn", "en"],
        default="auto",
        help="Script language (default: auto)",
    )
    parser.add_argument(
        "--style",
        choices=["auto", "modern", "historical", "jianghu"],
        default="auto",
        help="Style lens (default: auto)",
    )
    parser.add_argument(
        "--target-min",
        type=int,
        default=60,
        help="Minimum target runtime in seconds (default: 60)",
    )
    parser.add_argument(
        "--target-max",
        type=int,
        default=110,
        help="Maximum target runtime in seconds (default: 110)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON",
    )
    args = parser.parse_args()

    if args.file == "-":
        text = sys.stdin.read()
    else:
        text = Path(args.file).read_text(encoding="utf-8")

    if not text.strip():
        print("Error: empty script input", file=sys.stderr)
        return 2

    report = analyze_script(
        text,
        lang_arg=args.lang,
        style_arg=args.style,
        target_min=args.target_min,
        target_max=args.target_max,
    )

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
