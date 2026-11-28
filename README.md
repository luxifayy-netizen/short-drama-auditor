# short-drama-auditor

[中文版 README](./README.zh-CN.md)

**Zero-dependency CLI auditors for AI short-drama screenplays (CN & EN) and AI video storyboard prompts (Seedance 2.5/2.0, Kling 3.0, Google Veo 3.1, Omni 1.2).**

Stop guessing why AI scripts sound like stiff translationese or why AI video generators sprout extra people, lip-sync to voiceovers, or silently truncate your prompt at 2,000 characters.

---

## Why AI Scripts Sound Fake (Empirical Benchmarks)

Instead of vague rules like *"write more naturally"*, `audit_script.py` is calibrated against real large-scale corpora:
- **English Screenplay Corpus**: `617` movies / **`304,382`** spoken lines (`3,206,072` words; dramatic subset: `280,699` lines).
- **Chinese Public-Domain Vernacular & Historical Corpus**: `40` chapters / **`198,522`** CJK characters / **`3,159`** extracted utterances.

| Stylometric Signal | Real Human Screenplays / Classics | Typical AI Slop | What `audit_script.py` Catches |
| :--- | :--- | :--- | :--- |
| **Median Line Length (P50)** | **7.0 words** (EN) · **15.0 chars** (CN) | 18–25 words | Wall-of-text turns & missing short punches |
| **Burstiness CV (`std/mean`)** | **1.145** (EN) · **1.048** (CN) | `< 0.28` | Uniform, robotic sentence rhythm |
| **Modifier Density** | **0.45% `-ly`** (EN) · **0.96% `的/地`** (CN) | `3%–8%+` | Over-modified prose (`coldly`, `缓缓地`) |
| **EN Contraction Rate** | **92.8%** | `0%–35%` | Uncontracted textbook stiffness |
| **Short Punch Ratio** | **59.0%** (`≤8 words`) · **52.4%** (`≤15 chars`) | `< 15%` | Lack of clipped verbal sparring |
| **Questions vs. Exclamations** | **31.5% `?`** vs **8.5% `!`** (EN) | `> 50% !` | Exclamation-mark melodrama |

---

## Quickstart (Python 3 Stdlib Only — Zero `pip install`)

### 1. Audit a CN or EN Short-Drama Script (`audit_script.py`)

```bash
# Auto-detect language (cn/en) and style lens (modern/historical/jianghu)
python3 audit_script.py examples/cn_drama_bad.txt
python3 audit_script.py examples/cn_drama_good.txt --json

# Audit an overseas ReelShort-style English script
python3 audit_script.py examples/en_overseas_bad.txt --lang en
```

Checks:
- CN & EN AI-cliché blacklists (including fake-historical & chuunibyou clichés)
- Unshootable internal-monologue prose (`心里五味杂陈`, `swore to herself`)
- Estimated vertical-drama runtime (`60–110s` sweet spot) & wall-of-text turns
- Stylometric fingerprint: `burstiness_cv`, `short_punch_ratio`, `modifier_density_pct`, and `en_contraction_rate`

### 2. Validate an AI Video Storyboard Prompt (`validate_prompt.py`)

```bash
python3 validate_prompt.py examples/seedance_broken.txt --model seedance20
python3 validate_prompt.py my_prompt.txt --model seedance25 --json
```

Supported `--model` targets: `seedance25` (30s), `seedance20` (15s & **strict `≤ 2000`-char hard cap**), `kling30` (15s), `veo31` (8s), `omni12` (15s).

Checks:
- 4-block structural shell (`【基础设定】/【氛围与画质】/【声音】/【画面内容】` or EN `[SETUP]/[LOOK & LIGHTING]/[AUDIO]/[SHOT TIMELINE]`)
- Exact character ceiling (`Seedance 2.0 ≤ 2000` chars)
- Hollow tag pollution (`8k`, `masterpiece`, `cinematic ultra`)
- Unshootable literary physics (`心如刀割`, `怒火中烧`, `heartbroken inside`)
- Shot timeline integrity (starts at `0s`, no overlaps, no gaps `>1.0s`, within model ceiling)
- **Dialogue duration budget** (flags when quoted speech + pauses exceed total timeline seconds)
- Spatial person-count lock (`恰好N人` / `Exactly N`), voiceover lip-sync rules, and multi-motion conflicts

---

## Want the Full Auto-Rewriting & Director Agent Skills?

This open-source repository provides the **diagnostic & validation engines** (detecting what breaks).

If you want your AI Agent (Codex, Claude Code, WorkBuddy, etc.) to **automatically rewrite AI-slop scripts into human vertical dramas** and **compile scripts into hallucination-proof Seedance 2.5 / 2.0 / Kling / Veo 3.1 prompts** (with 5 free trials included):

- **Full Commercial Agent Skills (SkillPay Creator Shelf)**: [https://skillpay.alipay.com/public/benny](https://skillpay.alipay.com/public/benny)
  1. `short-drama-humanizer` — Bilingual Script Doctor, 3 Style Lenses (Modern / Historical Intrigue / Jianghu Grit) & ReelShort Transcreation
  2. `cinema-storyboard-director` — 4-Block Spatial Anti-Hallucination Contract, 8-Dim Micro-Acting & Cross-Model Compiler

---

## License

MIT — Free for personal and commercial auditing workflows.
