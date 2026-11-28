# short-drama-auditor（开源体检工具）

[English README](./README.md)

**零依赖 Python 3 开源体检工具：包含「中英双语短剧去 AI 味剧本打分器」与「Seedance / 可灵 / Veo 视频分镜提示词防翻车校验器」。**

---

## 为什么 AI 写的短剧与分镜总是一眼假、总翻车？

本仓库里的量化阈值不是拍脑袋定的，而是基于真实大规模语料统计校准：
- **英文真实影视剧本语料**：`617` 部电影、**`304,382`** 条真实口语台词；
- **中文公版演义与话本语料**：`40` 回/卷、**`198,522`** 汉字、**`3,159`** 条抽取对话。

| 实证指标 | 真实人类好戏 | AI 常见废稿 | 脚本检测能力 |
| :--- | :--- | :--- | :--- |
| **每句中位数 (P50)** | 英文 `7.0 词` · 中文 `15.0 字` | 18–25 词长句 | 抓出超长台词墙与慢热旁白 |
| **句长参差度 Burstiness CV** | 英文 `1.145` · 中文 `1.048` | `< 0.28` | 识别句句均长齐平的机器朗读感 |
| **修饰词密度** | `-ly` 仅 `0.45%` · `的/地` 仅 `0.96%` | `3%–8%+` | 拦截堆砌形容词/副词 |
| **英文口语缩写率** | `92.8%` | `0%–35%` | 揪出中式教科书直译腔 |

---

## 快速上手（无需 `pip install`，Python 3 直接跑）

### 1. 短剧剧本去 AI 味体检（`audit_script.py`）
```bash
python3 audit_script.py examples/cn_drama_bad.txt
python3 audit_script.py examples/cn_drama_good.txt --json
python3 audit_script.py examples/en_overseas_bad.txt --lang en
```

### 2. AI 视频分镜提示词防翻车校验（`validate_prompt.py`）
```bash
python3 validate_prompt.py examples/seedance_broken.txt --model seedance20
```
支持 `--model seedance25 | seedance20 | kling30 | veo31 | omni12`，自动检查四块结构完整性、`Seedance 2.0 ≤ 2000` 字符硬上限、时间轴重叠、台词朗读超时、旁白未闭唇、文学虚写与多运镜打架。

---

## 进阶：需要让 Agent 直接帮你「重写成活人剧本 + 编译不翻车分镜」？

本开源仓库提供**免费开源的体检与校验引擎**（帮你发现问题）。

如果你希望直接在 Codex / Claude Code / WorkBuddy / 豆包工作 等 Agent 里**一键把 AI 废稿洗成 100 分活人剧本**、**把剧本直接编译成 Seedance 2.5 / 可灵 / Veo 3.1 导演提示词**（含完整声线工程、26 组物理翻译表、三大风格透镜与中改英文化替换表）：

- **支付宝 SkillPay 完整云端 Skill（享 5 次免费试用）**：[https://skillpay.alipay.com/public/benny](https://skillpay.alipay.com/public/benny)
  - `short-drama-humanizer`：短剧「活人感」编剧引擎（都市 / 历史权谋 / 烟火江湖 / 出海本土化）
  - `cinema-storyboard-director`：导演级 AI 视频分镜引擎（四块防幻觉契约 / 八维微表演 / 翻车抢救）
