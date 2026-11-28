# short-drama-auditor（100% MIT 开源 AI 短剧编剧 × 导演分镜全套 Skill 与工具）

[English README](./README.md)

**100% MIT 全量开源：包含 2 套完整 Agent Skill（含全部方法论、语料校准表与防幻觉圣经）+ 3 个零依赖 Python 3 命令行工具。**

不再靠玄学调教为什么 AI 写的短剧一股翻译腔，也不再反复烧积分才发现即梦 Seedance / 可灵 / Google Veo 多长出路人、旁白乱张嘴、或超过 2000 字符被悄悄截断。

本仓库内**两套完整 Agent Skill（`SKILL.md` + 全部 `references/` 参考库）与 3 个体检/蒸馏脚本均以 MIT 协议 100% 公开开源**。

---

## 仓库内容总览（全部 MIT 开源）

```text
short-drama-auditor/
├── audit_script.py                 # CLI：中英短剧剧本去 AI 味与文体指纹打分器
├── validate_prompt.py              # CLI：Seedance / 可灵 / Veo / Omni 四块分镜校验器
├── distill_corpus.py               # CLI：私有语料 (.txt/.md/.srt) 无版权文体 DNA 蒸馏器
├── examples/                       # 正反对比示例剧本与翻车分镜
└── skills/
    ├── short-drama-humanizer/      # 完整编剧 Skill（SKILL.md + 7 份风格与实证参考库）
    │   └── scripts/audit_script.py
    └── cinema-storyboard-director/ # 完整分镜导演 Skill（SKILL.md + 5 份模型规范与诊断手册）
        └── scripts/validate_prompt.py
```

### 2 套完整 Agent Skill（`skills/`）

1. **[`skills/short-drama-humanizer/`](./skills/short-drama-humanizer/SKILL.md)** — **短剧「活人感」编剧引擎**
   - 基于大规模语料文体指纹改写 AI 废稿（删内心虚写、算小账潜台词、半口气钩子断章）
   - 内置三大风格透镜：**现代都市短剧 / 历史权谋 / 烟火江湖** + **中改英 ReelShort 出海本土化替换表** + 100 分剧本医生量表
2. **[`skills/cinema-storyboard-director/`](./skills/cinema-storyboard-director/SKILL.md)** — **导演级 AI 视频分镜引擎**
   - 四块结构防幻觉契约（锁死 `画面中恰好 N 人`、左右站位朝向、明确空气缝隙、剥离参考图棚拍白底）
   - 八维微表演与 26 组文学转物理动作翻译表（杜绝“心如刀割/怒火中烧”）
   - 跨模型编译器：适配 **Seedance 2.5（30s）**、**Seedance 2.0（15s，严格 ≤2000 字符）**、**可灵 Kling 3.0（15s）**、**Veo 3.1（8s 英文原生音画）**、**Omni 1.2（15s）** + 翻车急救手术台

#### 本地安装 Agent Skill（Claude Code / Codex / Cursor / OpenClaw / Antigravity）

```bash
git clone https://github.com/luxifayy-netizen/short-drama-auditor.git

# 安装到 Claude Code
cp -R short-drama-auditor/skills/* ~/.claude/skills/

# 安装到 Codex
cp -R short-drama-auditor/skills/* ~/.codex/skills/

# 安装到当前项目 Agent 目录（Cursor / Antigravity / OpenClaw）
mkdir -p .agents/skills && cp -R short-drama-auditor/skills/* .agents/skills/
```

---

## 为什么 AI 写的短剧与分镜总是一眼假、总翻车？

本仓库里的量化阈值不是拍脑袋定的，而是基于真实大规模语料统计校准：
- **英文真实影视剧本语料**：`617` 部电影、**`304,382`** 条真实口语台词（剧情片子集 `280,699` 条）；
- **中文公版演义与话本语料**：`40` 回/卷、**`198,522`** 汉字、**`3,159`** 条抽取对话。

| 实证指标 | 真实人类好戏 | AI 常见废稿 | 脚本检测能力 |
| :--- | :--- | :--- | :--- |
| **每句中位数 (P50)** | 英文 `7.0 词` · 中文 `15.0 字` | 18–25 词长句 | 抓出超长台词墙与慢热旁白 |
| **句长参差度 Burstiness CV** | 英文 `1.145` · 中文 `1.048` | `< 0.28` | 识别句句均长齐平的机器朗读感 |
| **修饰词密度** | `-ly` 仅 `0.45%` · `的/地` 仅 `0.96%` | `3%–8%+` | 拦截堆砌形容词/副词 |
| **英文口语缩写率** | `92.8%` | `0%–35%` | 揪出中式教科书直译腔 |

---

## 快速上手：3 个零依赖 Python 3 命令行工具（无需 `pip install`）

### 1. 短剧剧本去 AI 味体检（`audit_script.py`）
```bash
python3 audit_script.py examples/cn_drama_bad.txt
python3 audit_script.py examples/cn_drama_good.txt --json
python3 audit_script.py examples/en_overseas_bad.txt --lang en
```
自动检测中/英文与风格透镜（都市/历史/江湖），输出套话黑名单命中、拍不出来的心理描写、预估竖屏时长（`60–110s`）、`Burstiness CV` 与修饰词密度打分。

### 2. AI 视频分镜提示词防翻车校验（`validate_prompt.py`）
```bash
python3 validate_prompt.py examples/seedance_broken.txt --model seedance20
python3 validate_prompt.py my_prompt.txt --model seedance25 --json
```
支持 `--model seedance25 | seedance20 | kling30 | veo31 | omni12`，自动检查四块结构完整性、`Seedance 2.0 ≤ 2000` 字符硬上限、时间轴重叠/断档、台词朗读超时、旁白未闭唇、空洞画质词与多运镜打架。

### 3. 私有语料文体 DNA 蒸馏器（`distill_corpus.py`）
想让 AI 编剧学你手头自有剧本或字幕的说话节奏，又不想把版权原文塞进提示词？`distill_corpus.py` 可直接扫描本地 `.txt` / `.md` / `.srt` 字幕文件或目录（自动清洗 SRT 序号、时间轴与标签），提取**不含任何原文片段**的纯数值文体指纹：

```bash
# 蒸馏单个剧本或整个 .txt / .md / .srt 目录
python3 distill_corpus.py examples/cn_drama_good.txt --out my_dna.md
python3 distill_corpus.py ./my_subtitles_dir --lang auto --out style_dna.md
```
输出包含 `Mean / P50 / P75 / P90` 句长分位、`Burstiness CV`、短刀句占比、`的/地` 或 `-ly` 密度、英文缩写率及可直接喂给 AI 编剧的量化约束指令。

---

## 免配环境云端版 / 请作者喝杯咖啡（完全可选）

本仓库中的所有 Skill 规则、参考文档与 Python 脚本已 **100% MIT 协议免费开源**，开发者与极客直接 `git clone` 即可在本地永久使用。

如果是不熟悉 Git 和终端的编剧/视频创作者，想在手机或网页直接开箱免配环境试用（新用户含 5 次免费试用）——或者这组工具帮你省下了不少烧废的视频积分，想顺手请作者喝杯咖啡——也可以前往支付宝 SkillPay 云端托管版：
- **支付宝 SkillPay 云端免配货架（享 5 次免费试用）**：[https://skillpay.alipay.com/public/benny](https://skillpay.alipay.com/public/benny)

---

## License

MIT — 可自由用于个人及商业 AI 短剧创作与视频生产工作流。
