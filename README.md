# short-drama-auditor

[中文版 README](./README.zh-CN.md)

**100% MIT Open-Source AI Short-Drama Screenwriting & AI Video Storyboard Suite — 2 Complete Agent Skills + 3 Zero-Dependency Python CLI Tools.**

Stop guessing why AI scripts sound like stiff translationese or why AI video generators (Seedance 2.5/2.0, Kling 3.0, Google Veo 3.1, Omni 1.2) sprout extra people, lip-sync to voiceovers, or silently truncate prompts at 2,000 characters.

Everything—both complete Agent Skills (`SKILL.md` + all `references/` bibles) and all 3 deterministic Python 3 CLI scripts—is **100% open-source under the MIT License**.

---

## What's Inside (100% MIT Open-Source)

```text
short-drama-auditor/
├── audit_script.py                 # CLI: CN/EN script AI-slop & stylometry auditor
├── validate_prompt.py              # CLI: Seedance/Kling/Veo/Omni 4-block & budget validator
├── distill_corpus.py               # CLI: Private .txt/.md/.srt stylometric DNA distiller
├── examples/                       # Sample bad/good CN & EN scripts + broken Seedance prompt
└── skills/
    ├── short-drama-humanizer/      # Full Agent Skill (SKILL.md + 7 craft & empirical references)
    │   └── scripts/audit_script.py
    └── cinema-storyboard-director/ # Full Agent Skill (SKILL.md + 5 director & compiler references)
        └── scripts/validate_prompt.py
```

### 2 Complete Agent Skills (`skills/`)

1. **[`skills/short-drama-humanizer/`](./skills/short-drama-humanizer/SKILL.md)** — **Bilingual AI Short-Drama Script Engine**
   - Anti-AI voice rewriter grounded in corpus stylometry (no melodrama clichés, no unshootable inner monologue)
   - 3 style lenses: Modern Vertical Drama, Historical Intrigue, and Jianghu Grit
   - CN-to-EN ReelShort/overseas cultural transcreation rules + 100-point Script Doctor rubric
2. **[`skills/cinema-storyboard-director/`](./skills/cinema-storyboard-director/SKILL.md)** — **Director-Grade AI Video Storyboard Compiler**
   - 4-Block Spatial Anti-Hallucination Contract (`Exactly N people`, screen-left/right anchors, explicit separation)
   - 8-dimensional micro-acting & physical translation bible (no literary abstractions like *"heartbroken inside"*)
   - Cross-model compiler for **Seedance 2.5 (30s)**, **Seedance 2.0 (15s, ≤2,000 chars)**, **Kling 3.0 (15s)**, **Veo 3.1 (8s)**, and **Omni 1.2 (15s)** + Failure Diagnosis Doctor

#### Install Agent Skills (Claude Code / Codex / Cursor / OpenClaw / Antigravity)

```bash
git clone https://github.com/luxifayy-netizen/short-drama-auditor.git

# Claude Code
cp -R short-drama-auditor/skills/* ~/.claude/skills/

# Codex
cp -R short-drama-auditor/skills/* ~/.codex/skills/

# Project-local Agents (Cursor / Antigravity / OpenClaw)
mkdir -p .agents/skills && cp -R short-drama-auditor/skills/* .agents/skills/
```

---

## Why AI Scripts Sound Fake (Empirical Benchmarks)

Instead of vague rules like *"write more naturally"*, `short-drama-humanizer` and `audit_script.py` are calibrated against large-scale human corpora:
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

## Quickstart: 3 Zero-Dependency Python 3 CLI Tools (No `pip install`)

### 1. Audit a CN or EN Short-Drama Script (`audit_script.py`)

```bash
# Auto-detect language (cn/en) and style lens (modern/historical/jianghu)
python3 audit_script.py examples/cn_drama_bad.txt
python3 audit_script.py examples/cn_drama_good.txt --json

# Audit an overseas ReelShort-style English script
python3 audit_script.py examples/en_overseas_bad.txt --lang en
```

Checks CN/EN AI-cliché blacklists, unshootable inner-monologue prose, vertical-drama runtime (`60–110s` sweet spot), `burstiness_cv`, `short_punch_ratio`, `modifier_density_pct`, and `en_contraction_rate`.

### 2. Validate an AI Video Storyboard Prompt (`validate_prompt.py`)

```bash
python3 validate_prompt.py examples/seedance_broken.txt --model seedance20
python3 validate_prompt.py my_prompt.txt --model seedance25 --json
```

Supported `--model` targets: `seedance25` (30s), `seedance20` (15s & **strict `≤ 2000`-char hard cap**), `kling30` (15s), `veo31` (8s), `omni12` (15s). Checks 4-block structure, exact character ceiling, hollow tags (`8k`, `masterpiece`), literary abstractions, shot timeline overlaps/gaps, **dialogue duration budget**, person-count locks, voiceover lip-sync rules, and multi-motion conflicts.

### 3. Distill Your Private Corpus Stylometric DNA (`distill_corpus.py`)

Want your AI writer to match your own favorite shows or private script library without pasting copyrighted lines into prompts? `distill_corpus.py` processes local `.txt`, `.md`, or `.srt` subtitle files (automatically stripping SRT index numbers, timestamps, and HTML tags) and outputs a **copyright-safe numerical stylometric DNA guide** (zero raw excerpts copied):

```bash
# Distill a file or entire folder of .txt / .md / .srt scripts
python3 distill_corpus.py examples/cn_drama_good.txt --out my_dna.md
python3 distill_corpus.py ./my_srt_folder --lang auto --out style_dna.md
```

Sample output metrics:
- Line-length distribution (`Mean`, `P50`, `P75`, `P90`) & `Burstiness CV`
- Short-punch ratio (`≤10 chars` / `≤15 chars` or `≤8 words`)
- Modifier density (`的/地` or `-ly`), contraction rate, question/exclamation balance, and top spoken openers
- Ready-to-paste calibration directives for your writing Agent

---

## Optional Zero-Setup Hosted Version / Support the Author

Every Skill, reference table, and CLI script in this repository is **100% free and MIT open-source**—clone it, inspect it, and run it locally forever.

For creators who don't use Git or terminals and prefer zero-setup mobile/web access (with 5 free trials)—or if this repo saved you hours of wasted video credits and you'd like to buy the author a coffee—the exact same Skills are also hosted on Alipay SkillPay:
- **Alipay SkillPay Hosted Shelf (5 Free Trials)**: [https://skillpay.alipay.com/public/benny](https://skillpay.alipay.com/public/benny)

---

## License

MIT — Free for personal and commercial AI short-drama and video workflows.
