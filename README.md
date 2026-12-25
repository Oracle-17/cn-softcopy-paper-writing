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
    └── check_docx.py              # 检查 DOCX 元数据、金额一致性、残留词
```

## 快速开始

将整个目录放入你的技能目录即可被识别：

- WorkBuddy / Claude Code：`~/.workbuddy/skills/` 或项目级 `.workbuddy/skills/`

触发词示例：`软著`、`软件著作权`、`用户手册`、`源代码文档`、`AIGC`、`去AI化`、`论文`、`技术方案`、`报价单`。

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
