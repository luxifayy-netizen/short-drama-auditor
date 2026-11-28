#!/usr/bin/env python3
"""
Reusable Private Corpus Stylometry Distiller (Zero Copyright Risk).

Reads any local folder or file (.txt, .md, .srt) owned by the user, strips SRT
timestamps/markup, computes empirical stylometric DNA (Burstiness CV, short-punch
ratio, modifier density, contraction rate, punctuation cadence, top discourse
markers), and writes a copyright-safe distilled style summary Markdown file
without copying raw text excerpts.
"""

from __future__ import annotations

import argparse
import math
import re
import statistics
from collections import Counter
from pathlib import Path
from typing import Any


CJK_RE = re.compile(r"[\u4e00-\u9fff]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")
EN_CONTRACTIONS_RE = re.compile(
    r"\b(?:i'm|you're|we're|they're|he's|she's|it's|that's|what's|who's|there's|"
    r"don't|doesn't|didn't|can't|couldn't|won't|wouldn't|shouldn't|isn't|aren't|"
    r"wasn't|weren't|haven't|hasn't|hadn't|i'll|you'll|we'll|they'll|i've|you've|"
    r"let's|ain't|gonna|wanna)\b",
    re.IGNORECASE,
)
EN_UNCONTRACTED_RE = re.compile(
    r"\b(?:i\s+am|you\s+are|we\s+are|they\s+are|he\s+is|she\s+is|it\s+is|that\s+is|"
    r"do\s+not|does\s+not|did\s+not|cannot|can\s+not|could\s+not|will\s+not|would\s+not|"
    r"should\s+not|is\s+not|are\s+not|was\s+not|were\s+not|have\s+not|has\s+not|had\s+not|"
    r"i\s+will|you\s+will|let\s+us)\b",
    re.IGNORECASE,
)
NON_ADVERB_LY = {
    "only", "family", "early", "really", "likely", "ugly", "friendly", "lonely",
    "lovely", "holy", "silly", "belly", "ally", "reply", "supply", "apply", "daily",
}


def strip_srt(text: str) -> str:
    """Remove SRT index numbers and timestamp lines."""
    out_lines = []
    for line in text.splitlines():
        s = line.strip()
        if re.match(r"^\d+$", s):
            continue
        if re.match(r"^\d{2}:\d{2}:\d{2}[,\.]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[,\.]\d{3}", s):
            continue
        if s:
            out_lines.append(re.sub(r"<[^>]+>", "", s))
    return "\n".join(out_lines)


def percentile(sorted_vals: list[int], p: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = (len(sorted_vals) - 1) * (p / 100.0)
    lo, hi = math.floor(idx), math.ceil(idx)
    if lo == hi:
        return float(sorted_vals[lo])
    return sorted_vals[lo] * (hi - idx) + sorted_vals[hi] * (idx - lo)


def load_texts(input_path: Path) -> tuple[list[str], str]:
    files = (
        [input_path]
        if input_path.is_file()
        else sorted(p for p in input_path.rglob("*") if p.suffix.lower() in {".txt", ".md", ".srt"})
    )
    chunks: list[str] = []
    for f in files:
        raw = f.read_text(encoding="utf-8", errors="replace")
        if f.suffix.lower() == ".srt":
            raw = strip_srt(raw)
        chunks.append(raw)
    return [f.name for f in files], "\n".join(chunks)


def distill(text: str, lang: str, source_names: list[str]) -> str:
    if lang == "auto":
        lang = "cn" if len(CJK_RE.findall(text)) >= len(LATIN_WORD_RE.findall(text)) else "en"

    if lang == "cn":
        total_chars = len(CJK_RE.findall(text))
        sents = [s.strip() for s in re.split(r"[。！？\n]+", text) if len(CJK_RE.findall(s)) >= 2]
        lens = sorted(len(CJK_RE.findall(s)) for s in sents)
        mean_v = statistics.mean(lens) if lens else 0.0
        std_v = statistics.pstdev(lens) if len(lens) > 1 else 0.0
        cv = std_v / mean_v if mean_v > 0 else 0.0
        short_10 = sum(1 for x in lens if x <= 10) / len(lens) * 100 if lens else 0.0
        short_15 = sum(1 for x in lens if x <= 15) / len(lens) * 100 if lens else 0.0
        de_density = (text.count("的") + text.count("地")) / total_chars * 100 if total_chars else 0.0
        excl_pct = text.count("！") / len(lens) * 100 if lens else 0.0
        quest_pct = text.count("？") / len(lens) * 100 if lens else 0.0

        return f"""# 私有语料文体 DNA 蒸馏摘要（中文 · 无版权原文）

- **分析样本**：{len(source_names)} 个文件（`{total_chars:,}` 汉字，`{len(lens):,}` 句）
- **句长分布**：均值 `{mean_v:.1f} 字`｜P50 `{percentile(lens, 50):.1f} 字`｜P75 `{percentile(lens, 75):.1f} 字`｜P90 `{percentile(lens, 90):.1f} 字`
- **句长参差度（Burstiness CV）**：`{cv:.3f}`（目标保持 > 0.45，避免 AI 均长句）
- **短刀句占比**：≤10字 `{short_10:.1f}%`｜≤15字 `{short_15:.1f}%`
- **修饰词密度（`的/地`）**：`{de_density:.2f}%`（低于 7% 为佳）
- **情绪标点倾向**：问号率 `{quest_pct:.1f}%`｜感叹号率 `{excl_pct:.1f}%`

## 喂给 AI 编剧的执行约束
1. 写戏时句长必须拉开落差（短反问 + 实账短句交替），保持 `P50 ≈ {percentile(lens, 50):.0f} 字`、短句占比不低于 `{max(25, round(short_15))}%`。
2. 动作与对白中严格压低 `的/地` 修饰密度（目标 ≤ `{max(3.5, round(de_density, 1))}%`），把形容词转成动词和道具。
3. 以问句施压、潜台词反问替代纯感叹号宣泄。
"""
    else:
        words = LATIN_WORD_RE.findall(text)
        total_words = len(words)
        sents = [s.strip() for s in re.split(r"[.!?\n]+", text) if len(LATIN_WORD_RE.findall(s)) >= 2]
        lens = sorted(len(LATIN_WORD_RE.findall(s)) for s in sents)
        mean_v = statistics.mean(lens) if lens else 0.0
        std_v = statistics.pstdev(lens) if len(lens) > 1 else 0.0
        cv = std_v / mean_v if mean_v > 0 else 0.0
        short_8 = sum(1 for x in lens if x <= 8) / len(lens) * 100 if lens else 0.0
        c = len(EN_CONTRACTIONS_RE.findall(text))
        u = len(EN_UNCONTRACTED_RE.findall(text))
        contr = (c / (c + u) * 100) if (c + u) else 100.0
        ly = sum(1 for w in words if len(w) > 4 and w.lower().endswith("ly") and w.lower() not in NON_ADVERB_LY)
        ly_density = ly / total_words * 100 if total_words else 0.0
        openers = Counter(LATIN_WORD_RE.findall(s)[0].lower() for s in sents if LATIN_WORD_RE.findall(s))

        return f"""# Private Corpus Stylometric DNA Summary (EN · Zero Raw Text)

- **Sample**: {len(source_names)} files (`{total_words:,}` words, `{len(lens):,}` utterances)
- **Line Length**: Mean `{mean_v:.1f}` | P50 `{percentile(lens, 50):.1f}` | P75 `{percentile(lens, 75):.1f}` | P90 `{percentile(lens, 90):.1f}` words
- **Burstiness CV**: `{cv:.3f}`
- **Short Punch (≤8 words)**: `{short_8:.1f}%`
- **Contraction Rate**: `{contr:.1f}%`
- **`-ly` Adverb Density**: `{ly_density:.2f}%`
- **Top Spoken Openers**: {', '.join(f'`{w}` ({n})' for w, n in openers.most_common(10))}

## Calibration Directives
1. Keep dialogue punchy around P50 `{percentile(lens, 50):.0f}` words with ≥`{max(35, round(short_8))}%` lines at ≤8 words.
2. Enforce natural contractions around `{max(70, round(contr))}%`+ and keep `-ly` adverbs under `{max(2.5, round(ly_density + 1.0, 1))}%`.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Distill private corpus stylometric DNA into a copyright-safe Markdown guide.")
    parser.add_argument("input", help="File or directory containing .txt, .md, or .srt files")
    parser.add_argument("--out", required=True, help="Output Markdown path")
    parser.add_argument("--lang", choices=["auto", "cn", "en"], default="auto")
    args = parser.parse_args()

    names, text = load_texts(Path(args.input))
    if not text.strip():
        raise SystemExit("No readable text found in input path.")
    md = distill(text, args.lang, names)
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    print(f"Distilled {len(names)} file(s) -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
