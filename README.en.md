# Softcopy & Paper Writing Assistant

> ⚠️ **Compliance Notice (Read First)**
>
> 1. This skill is intended only for organizing **materials you or your organization genuinely own the copyright to**, and for format normalization.
> 2. Do not use it to fabricate development facts, invent software features, misappropriate others' work, tamper with ownership information, or ghostwrite academic work.
> 3. "Trace cleaning" only refers to removing **invalid metadata left behind by document-generation tools** (e.g., the default `python-docx` author, template residue attributes). Ownership fields such as author, copyright holder, development completion date, and publication status **must remain truthful and must not be altered**.
> 4. "De-AI rewriting / paraphrasing" is only for adjusting writing style. You must comply with the academic rules of your school or organization and the submission requirements of the target detection platform. No detection score is guaranteed or fabricated.
> 5. Commercial quotes and proposals must be confirmed by the commissioning party before issuance. Do not invent qualifications, case studies, or clients.
> 6. Users bear sole responsibility for the authenticity and compliance of their materials; the authors accept no liability for misuse.

An AI skill package (Skill) for Chinese-language writing workflows. It chains together "write materials → pass AIGC detection → clean invalid metadata → verify against source code" into a reusable pipeline.

## Use Cases

| Scenario | Deliverables |
|---|---|
| Software copyright registration (China) | User manual, source-code document, application form draft, declaration page text |
| Thesis / course project | Technical proposal, requirements analysis, system design, implementation, test report |
| Business quotation | Technical proposal + multi-tier quotation + watermarked PDF |

## Key Capabilities

- **Specification-compliant output**: headers and footers, cover page, page numbers, and source-code documents (first 30 + last 30 pages, ≥ 50 lines per page, zero comments and zero blank lines)
- **AIGC detection iteration**: parses reports from Zhuque / CNKI / VIP (including image-based PDFs), locates high-scoring paragraphs by segment AIGC value, and rewrites them
- **Invalid metadata cleanup**: detects generation traces such as `creator=python-docx`, `Microsoft Macintosh Word`, the template's `2013-12-23` creation date, and AIGC custom properties
- **Docs vs. code consistency**: every button, menu, table name, column name, and algorithm mentioned in the docs must be greppable in the source code
- **Bundled scripts**: source-code cleaning, PDF watermarking, DOCX consistency checking

## Repository Structure

```
.
├── SKILL.md                       # Skill entry (workflow + rules + index)
├── README.md                      # Chinese README
├── README.en.md                   # English README
├── LICENSE                        # MIT
├── requirements.txt
├── references/
│   ├── softcopy-rules.md          # Hard formatting rules for software copyright filings
│   ├── de-ai-rewrite.md           # De-AI rewriting rules and examples
│   ├── docx-pitfalls.md           # DOCX generation pitfalls
│   └── evidence-check.md          # How to verify docs against source code
└── scripts/
    ├── clean_source.py            # Strip comments / blank lines / docstrings for submission
    ├── add_watermark.py           # Batch-watermark PDFs
    └── check_docx.py              # Check DOCX metadata, amount consistency, residual terms
```

## Quick Start

Drop this directory into your skills folder:

- WorkBuddy / Claude Code: `~/.workbuddy/skills/` or project-level `.workbuddy/skills/`

Example trigger words (Chinese): `软著`, `软件著作权`, `用户手册`, `源代码文档`, `AIGC`, `去AI化`, `论文`, `技术方案`, `报价单`.

### Dependencies

```bash
pip install -r requirements.txt
# Optional: pip install black (used for Python line wrapping in clean_source.py; skipped if absent)
```

### Script Usage

```bash
# 1. Clean source code (.py uses full AST cleanup; .js/.java etc. use conservative cleanup; single-file failures don't abort)
python scripts/clean_source.py --src ./src --out ./cleaned --ext .py --line 88
python scripts/clean_source.py --src ./src --out ./cleaned --ext .js .ts --keep-docstrings

# 2. Watermark PDFs (tiled by default; can skip cover pages; supports single pages / lists / ranges)
python scripts/add_watermark.py --pdf manual.pdf --text "Example System V1.0" \
    --angle 35 --alpha 0.26 --skip-pages 1
python scripts/add_watermark.py --pdf a.pdf b.pdf --text "Internal Only" --no-tile

# 3. Check DOCX properties and residual terms (exit code 1 on residual hits or forbid matches, CI-friendly)
python scripts/check_docx.py --docx manual.docx --expect "19,370" --forbid "19,000"
python scripts/check_docx.py --docx manual.docx --forbid "old draft" --json
```

| Script | Exit Codes |
|---|---|
| `check_docx.py` | `0` pass / `1` residual terms or forbid matches / `2` invalid input |
| `clean_source.py` | `0` all succeeded / `1` some files failed / `2` invalid input |
| `add_watermark.py` | `0` all succeeded / `1` some files failed |

## Scope & Limitations

- De-AI rewriting is probabilistic; no specific score is guaranteed. Iterate based on detection reports.
- You are responsible for the correctness of document content; this skill only ensures that "everything written can be traced to code".
- Copyright ownership is ultimately determined by the review of the Copyright Protection Center. Works created in the course of employment must be applied for by the employer.
- Please follow the academic rules and submission requirements of your school, organization, and target platform.

## License

[MIT](LICENSE)
