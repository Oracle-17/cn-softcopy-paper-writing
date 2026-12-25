# 软著与论文写作助手

简体中文 | [English](README.en.md)

> ⚠️ **合规使用声明（请先阅读）**
>
> 1. 本技能仅用于整理**本人或本单位享有著作权**的真实材料，以及做格式规范化。
> 2. 禁止用于伪造开发事实、编造软件功能、冒用他人成果、篡改权属信息或代写学术成果。
> 3. 「清痕」仅指清理文档**生成工具遗留的无效元数据**（如 `python-docx` 默认作者、模板残留属性）；作者、著作权人、开发完成日期、发表状态等权属字段**必须保持真实，不得篡改**。
> 4. 「去 AI 化 / 降重」仅用于调整表达风格，须遵守所在学校 / 单位的学术规范及目标检测平台的提交要求，不保证、不伪造检测结果。
> 5. 商业报价与方案由委托方确认后出具，不得虚构资质、案例或客户。
> 6. 使用者应自行承担材料真实性与合规责任；作者不对违规使用承担任何责任。

一个面向中文写作场景的 AI 技能包（Skill），把「写材料 → 过 AIGC 检测 → 清无效元数据 → 核对代码」串成一条可复用流水线。

## 适用场景

| 场景 | 产出 |
|---|---|
| 软著登记 | 用户手册（说明书）、源代码文档、填表底稿、声明页文字 |
| 毕业论文 / 课程设计 | 技术方案、需求分析、系统设计、实现、测试报告 |
| 商务报价 | 技术方案 + 多档报价单 + 带水印 PDF |

## 能力亮点

- **按规范生成**：软著页眉页脚、封面、页码、代码文档（前 30 + 后 30 页、每页 ≥ 50 行、零注释零空行）
- **AIGC 检测迭代**：解析朱雀 / 知网 / 维普报告（含图片 PDF），按片段 AIGC 值定位高分段落并改写
- **清无效元数据**：识别 `creator=python-docx`、`Microsoft Macintosh Word`、`2013-12-23` 模板创建时间、AIGC 自定义属性等生成痕迹
- **内容对代码**：文档中每个按钮、菜单、表名、列名、算法均要求能在源码中 grep 到
- **配套脚本**：源码清洗、PDF 加水印、DOCX 一致性核查

## 目录结构

```
.
├── SKILL.md                       # 技能主文件（工作流 + 铁律 + 索引）
├── README.md                      # 中文说明
├── README.en.md                   # English README
├── LICENSE                        # MIT
├── requirements.txt
├── references/
│   ├── softcopy-rules.md          # 软著格式硬规则
│   ├── de-ai-rewrite.md           # 去 AI 化改写规则与案例
│   ├── docx-pitfalls.md           # DOCX 生成踩坑手册
│   └── evidence-check.md          # 内容与代码一致性核对方法
└── scripts/
    ├── clean_source.py            # 去注释 / 空行 / docstring，输出可提交源码
    ├── add_watermark.py           # 给 PDF 批量加水印
    ├── check_docx.py              # 检查 DOCX 元数据、金额一致性、残留词
    └── install.py                 # 一键安装到多个宿主技能目录
```

## 多软件兼容（Agent Skills 标准）

本技能遵循 **Agent Skills 开放标准**（一个带 YAML frontmatter 的 `SKILL.md` + `scripts/` + `references/`），同一份目录可被下列软件直接加载，无需为每个软件改写：

| 软件 | 是什么 | 个人技能目录 | 调用方式 |
|---|---|---|---|
| **Claude Code** | Anthropic 的终端编程 Agent | `~/.claude/skills/` | 自动发现，或 `/skills` 浏览 |
| **OpenAI Codex**（CLI / IDE 扩展 / ChatGPT 桌面端） | OpenAI 的编程 Agent，能在本地改代码、跑测试 | `~/.agents/skills/`（旧版兼容 `~/.codex/skills/`） | `/skills` 浏览，`$cn-softcopy-paper-writing` 显式调用 |
| **DeepSeek Harness（DSH）** | DeepSeek 开源的智能体运行时（「一切皆插件」、模型无关，可接 40+ 家模型） | 装 `dsh-agent-skills` 插件后自动扫描 `~/.agents/`、`~/.claude/`、`~/.codex/`、`~/.config/opencode/`、`~/.gemini/` 下的 `skills/` | 设置 → Agent Skills 里启用 |
| **Gemini CLI** | Google 的终端 AI Agent | `~/.gemini/skills/` | 自动发现 |
| **OpenCode** | 开源终端编程 Agent | `~/.config/opencode/skills/` | 自动发现 |
| **GitHub Copilot**（VS Code / CLI） | GitHub 的 AI 编程助手 | `~/.copilot/skills/`（项目级 `.github/skills/`） | 聊天 / Agent 模式自动发现 |
| **WorkBuddy** | 腾讯的桌面 AI 工作台 | `~/.workbuddy/skills/` | 对话中自动触发 |

> 通用规则：**安装后的文件夹名必须与技能名一致**，即 `cn-softcopy-paper-writing/`（对应 `SKILL.md` 里的 `name`），否则部分宿主会静默忽略。

### 安装

```bash
# 方式一：直接克隆到目标宿主目录（目录名即技能名）
git clone https://github.com/Oracle-17/cn-softcopy-paper-writing.git ~/.claude/skills/cn-softcopy-paper-writing
# 换成 ~/.agents/skills/...（Codex）、~/.gemini/skills/...（Gemini）等即可

# 方式二：用安装脚本一次拷到多个宿主（--force 覆盖旧版本）
python scripts/install.py --target all
python scripts/install.py --target claude,codex --force
python scripts/install.py --list        # 只查看各宿主目标路径
```

Windows PowerShell 示例：

```powershell
git clone https://github.com/Oracle-17/cn-softcopy-paper-writing.git "$HOME\.claude\skills\cn-softcopy-paper-writing"
python scripts/install.py --target claude,codex
```

### 触发词

`软著`、`软件著作权`、`用户手册`、`源代码文档`、`AIGC`、`去AI化`、`论文`、`技术方案`、`报价单`；英文：`China software copyright filing`、`user manual`、`de-AI rewriting`、`AIGC detection`、`thesis writing`、`technical proposal`、`quotation`。

### 依赖

```bash
pip install -r requirements.txt
# 可选：pip install black（clean_source.py 用于 Python 折行，未安装自动跳过）
```

### 脚本用法

```bash
# 1. 清洗源代码（.py 走 AST 深度清理；.js/.java 等保守清理；单文件失败不中断）
python scripts/clean_source.py --src ./src --out ./cleaned --ext .py --line 88
python scripts/clean_source.py --src ./src --out ./cleaned --ext .js .ts --keep-docstrings

# 2. 给 PDF 加水印（默认平铺，可跳过封面；支持单页/页码列表/区间）
python scripts/add_watermark.py --pdf manual.pdf --text "示例系统 V1.0" \
    --angle 35 --alpha 0.26 --skip-pages 1
python scripts/add_watermark.py --pdf a.pdf b.pdf --text "内部资料" --no-tile

# 3. 检查 DOCX 属性与残留（发现残留或 forbid 命中时退出码为 1，可用于 CI）
python scripts/check_docx.py --docx manual.docx --expect "19,370" --forbid "19,000"
python scripts/check_docx.py --docx manual.docx --forbid "旧方案" --json
```

| 脚本 | 退出码 |
|---|---|
| `check_docx.py` | `0` 通过 / `1` 有残留或 forbid 命中 / `2` 输入错误 |
| `clean_source.py` | `0` 全部成功 / `1` 存在失败文件 / `2` 输入错误 |
| `add_watermark.py` | `0` 全部成功 / `1` 存在失败文件 |

## 说明与边界

- 去 AI 化是概率博弈，不保证降到某个分数，需按检测报告迭代。
- 文档内容正确性由使用者负责，本技能只保证「写到的有代码依据」。
- 软件著作权归属以版权中心审查为准，涉及职务成果须由单位申请。
- 请遵守所在学校 / 单位及目标平台的学术规范与提交要求。

## License

[MIT](LICENSE)
