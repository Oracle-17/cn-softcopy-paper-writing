#!/usr/bin/env python3
"""检查 DOCX 的元数据痕迹、内容一致性、残留词。

用法：
  python check_docx.py --docx a.docx [--expect "19,370" ...] [--forbid "19,000" "方案稿"] [--json]

输出：
  - docProps 属性（Application / AppVersion / TotalTime / creator / created / custom）
  - 敏感残留（AIGC / python-docx / Macintosh / 2013-12-23 / Tencent office）
  - 正文命中统计（expect 应出现，forbid 应为 0）
  - 段落数、表格数、节数

退出码：0 通过；1 存在残留或 forbid 命中；2 输入错误。
本脚本只读检查，不修改任何文件。
"""
from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET

BAD_FIELDS = ("AIGC", "python-docx", "Macintosh", "2013-12-23", "Tencent office")
PROP_PARTS = ("docProps/app.xml", "docProps/core.xml", "docProps/custom.xml")


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _field(root, name: str) -> str:
    if root is None:
        return ""
    for el in root.iter():
        if _local(el.tag) == name:
            return (el.text or "").strip()
    return ""


def _custom(root) -> dict:
    out = {}
    if root is None:
        return out
    for el in root.iter():
        if _local(el.tag) != "property":
            continue
        key = el.attrib.get("name", "")
        val = ""
        for child in el:
            val = (child.text or "").strip()
            break
        if not val:
            val = (el.text or "").strip()
        out[key] = val
    return out


def inspect(path: Path, expect: list, forbid: list) -> dict:
    if not path.is_file():
        raise FileNotFoundError(f"文件不存在：{path}")
    try:
        zf = zipfile.ZipFile(path)
    except zipfile.BadZipFile as exc:
        raise ValueError(f"不是有效的 DOCX（zip）文件：{path}") from exc

    with zf:
        names = zf.namelist()
        roots, texts = {}, {}
        for part in PROP_PARTS:
            if part not in names:
                roots[part], texts[part] = None, ""
                continue
            raw = zf.read(part).decode("utf-8", "ignore")
            texts[part] = raw
            try:
                roots[part] = ET.fromstring(raw)
            except ET.ParseError:
                roots[part] = None

    props_text = "\n".join(texts.values())
    bad = {f: (f in props_text) for f in BAD_FIELDS}

    app, core, custom_root = roots[PROP_PARTS[0]], roots[PROP_PARTS[1]], roots[PROP_PARTS[2]]
    props = {
        "Application": _field(app, "Application"),
        "AppVersion": _field(app, "AppVersion"),
        "TotalTime": _field(app, "TotalTime"),
        "creator": _field(core, "creator"),
        "lastModifiedBy": _field(core, "lastModifiedBy"),
        "created": _field(core, "created"),
        "modified": _field(core, "modified"),
        "custom": _custom(custom_root),
    }

    body, stats = "", {"paragraphs": 0, "tables": 0, "sections": 0, "docx_read": False}
    try:
        import docx  # type: ignore

        d = docx.Document(str(path))
        stats = {
            "paragraphs": len(d.paragraphs),
            "tables": len(d.tables),
            "sections": len(d.sections),
            "docx_read": True,
        }
        chunks = [p.text for p in d.paragraphs]
        for t in d.tables:
            for row in t.rows:
                for cell in row.cells:
                    chunks.append(cell.text)
        body = "\n".join(chunks)
    except ImportError:
        pass
    except Exception:
        pass

    expect_hits = {e: body.count(e) for e in expect}
    forbid_hits = {f: body.count(f) for f in forbid}

    notes = []
    ok = not any(bad.values()) and all(v == 0 for v in forbid_hits.values())
    if (expect or forbid) and not stats["docx_read"]:
        ok = False
        notes.append("未能读取正文（python-docx 不可用或文档损坏），expect/forbid 无法核验")

    return {
        "file": str(path),
        "ok": ok,
        "bad_fields": bad,
        "properties": props,
        "stats": stats,
        "expect": expect_hits,
        "forbid": forbid_hits,
        "notes": notes,
    }


def print_report(r: dict) -> None:
    bad = r["bad_fields"]
    p = r["properties"]
    s = r["stats"]

    print(f"文件: {r['file']}")
    print(f"段落={s['paragraphs']} 表格={s['tables']} 节={s['sections']}")
    print("---- 属性 ----")
    print(f"  Application     : {p['Application'] or '-'}")
    print(f"  AppVersion      : {p['AppVersion'] or '-'}")
    print(f"  TotalTime       : {p['TotalTime'] or '-'}")
    print(f"  creator         : {p['creator'] or '-'}")
    print(f"  lastModifiedBy  : {p['lastModifiedBy'] or '-'}")
    print(f"  created         : {p['created'] or '-'}")
    print(f"  modified        : {p['modified'] or '-'}")
    if p["custom"]:
        for k, v in p["custom"].items():
            print(f"  custom.{k}  : {v or '(空)'}")

    print("---- 敏感残留 ----")
    for f, hit in bad.items():
        print(f"  {f:16s}: {'❌ 存在' if hit else '✅ 无'}")

    if r["expect"]:
        print("---- expect 应出现 ----")
        for k, v in r["expect"].items():
            print(f"  {k!r}: {v} 次")
    if r["forbid"]:
        print("---- forbid 应为 0 ----")
        for k, v in r["forbid"].items():
            print(f"  {k!r}: {'✅ 0' if v == 0 else f'❌ {v} 次'}")

    for n in r["notes"]:
        print(f"提示：{n}")
    print("结论：✅ 通过" if r["ok"] else "结论：❌ 未通过")


def main() -> int:
    ap = argparse.ArgumentParser(description="检查 DOCX 元数据痕迹、金额/用词一致性")
    ap.add_argument("--docx", required=True)
    ap.add_argument("--expect", nargs="*", default=[])
    ap.add_argument("--forbid", nargs="*", default=[])
    ap.add_argument("--json", action="store_true", help="输出 JSON（便于 CI 消费）")
    a = ap.parse_args()

    try:
        report = inspect(Path(a.docx), a.expect, a.forbid)
    except (FileNotFoundError, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 2

    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print_report(report)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
