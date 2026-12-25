#!/usr/bin/env python3
"""去注释、去空行、去 docstring，输出可提交的源码副本。

用法：
  python clean_source.py --src <源目录或文件> --out <输出目录> \
      [--ext .py .js] [--line 88] [--keep-docstrings]

- .py 文件：AST 去 docstring + tokenize 去注释 + 去空行，可选 black 折行
- 其他语言：保守清理（整行注释 + 空行），不改变代码语义
- 单个文件失败只记录并跳过，不中断整批
- 不修改源文件，只写输出目录

依赖：标准库；可选 black（仅 Python 折行）。
退出码：0 全部成功；1 存在失败文件。
"""
from __future__ import annotations

import argparse
import ast
import io
import sys
import tokenize
from pathlib import Path
from typing import List, Tuple

EXCLUDE_DIRS = {
    ".git", ".hg", ".svn", "__pycache__", ".venv", "venv", "env",
    "node_modules", "dist", "build", ".idea", ".vscode",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", "site-packages",
}

HASH_EXTS = {".py", ".sh", ".bash", ".zsh", ".rb", ".yaml", ".yml", ".toml",
             ".r", ".pl", ".ps1", ".env"}
SLASH_EXTS = {".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".h", ".cpp", ".hpp",
              ".cc", ".cs", ".go", ".rs", ".kt", ".swift", ".php", ".scss", ".css",
              ".less", ".dart", ".scala"}
HTML_EXTS = {".html", ".htm", ".xml", ".vue", ".svg"}


# ---------------- Python ----------------

def docstring_ranges(tree: ast.AST):
    removals: List[Tuple[int, int]] = []
    passes: List[Tuple[int, int]] = []

    def handle(body):
        if not body:
            return
        first = body[0]
        if (isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)):
            s = first.lineno
            e = getattr(first, "end_lineno", None) or first.lineno
            removals.append((s, e))
            if len(body) == 1:
                passes.append((e, first.col_offset))

    handle(tree.body)
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            handle(node.body)
    return removals, passes


def comment_cols(source: str) -> dict:
    cols = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                cols[tok.start[0]] = tok.start[1]
    except (tokenize.TokenError, IndentationError):
        pass
    return cols


def strip_empty(src: str, drop_doc: bool = True) -> str:
    tree = ast.parse(src)
    removals, passes = docstring_ranges(tree) if drop_doc else ([], [])

    # 注意：用原始源码计算注释列，避免删行后行号错位
    comments = comment_cols(src)
    lines = src.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    drop = set()
    for s, e in removals:
        drop.update(range(s, e + 1))
    pass_at = {e: c for e, c in passes}
    out = []
    for i, line in enumerate(lines, 1):
        if i in drop:
            if i in pass_at:
                out.append(" " * pass_at[i] + "pass")
            continue
        if i in comments:
            line = line[:comments[i]]
        line = line.rstrip()
        if line.strip():
            out.append(line)
    return "\n".join(out)


def try_black(text: str, line: int) -> str:
    try:
        import black  # type: ignore
        return black.format_str(text, mode=black.Mode(line_length=line))
    except Exception:
        return text


def clean_python(src: str, line: int, drop_doc: bool = True) -> str:
    try:
        cleaned = strip_empty(src, drop_doc=drop_doc)
        out = try_black(cleaned, line)
        ast.parse(out)
        return "\n".join(l.rstrip() for l in out.split("\n") if l.strip())
    except Exception:
        # 语法不完整等情况：退化为保守清理，不强行去 docstring
        cleaned = strip_empty(src, drop_doc=False)
        out = try_black(cleaned, line)
        return "\n".join(l.rstrip() for l in out.split("\n") if l.strip())


# ---------------- 其他语言（保守清理） ----------------

def clean_generic(src: str, ext: str) -> str:
    slash = ext in SLASH_EXTS
    hashc = ext in HASH_EXTS
    html = ext in HTML_EXTS

    lines = src.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out, in_block, block_end = [], False, ""
    for line in lines:
        s = line.strip()
        if in_block:
            if block_end in s:
                in_block = False
                tail = s.split(block_end, 1)[1].strip()
                if tail:
                    out.append(tail)
            continue
        if slash and s.startswith("/*"):
            if "*/" in s:
                tail = s.split("*/", 1)[1].strip()
                if tail:
                    out.append(tail)
            else:
                in_block, block_end = True, "*/"
            continue
        if html and s.startswith("<!--"):
            if "-->" in s:
                tail = s.split("-->", 1)[1].strip()
                if tail:
                    out.append(tail)
            else:
                in_block, block_end = True, "-->"
            continue
        if not s:
            continue
        if slash and s.startswith("//"):
            continue
        if hashc and s.startswith("#"):
            continue
        out.append(line.rstrip())
    return "\n".join(out)


def clean_one(src: str, ext: str, line: int = 88, drop_doc: bool = True) -> str:
    if ext == ".py":
        return clean_python(src, line, drop_doc)
    return clean_generic(src, ext)


# ---------------- CLI ----------------

def collect(src: Path, exts) -> List[Path]:
    if src.is_file():
        return [src]
    found = set()
    for ext in exts:
        found.update(src.rglob(f"*{ext}"))
    return sorted(
        p for p in found
        if not any(part in EXCLUDE_DIRS for part in p.relative_to(src).parts)
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="清洗源码：去注释、去空行、去 docstring")
    ap.add_argument("--src", required=True, help="源目录或单个文件")
    ap.add_argument("--out", required=True, help="输出目录")
    ap.add_argument("--ext", nargs="+", default=[".py"], help="要处理的扩展名，如 .py .js .java")
    ap.add_argument("--line", type=int, default=88, help="black 折行长度（仅 Python）")
    ap.add_argument("--keep-docstrings", action="store_true", help="保留 docstring（仅 Python）")
    a = ap.parse_args()

    src, out = Path(a.src), Path(a.out)
    if not src.exists():
        print(f"错误：源路径不存在：{src}", file=sys.stderr)
        return 2

    exts = [e if e.startswith(".") else "." + e for e in a.ext]
    files = collect(src, exts)
    if not files:
        print(f"错误：在 {src} 下没有找到 {exts} 文件", file=sys.stderr)
        return 2

    total, failures = 0, []
    for f in files:
        ext = f.suffix.lower()
        rel = f.name if src.is_file() else f.relative_to(src)
        try:
            text = f.read_text(encoding="utf-8-sig", errors="replace")
            cleaned = clean_one(text, ext, a.line, drop_doc=not a.keep_docstrings)
            dst = out / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(cleaned + "\n", encoding="utf-8")
            n = cleaned.count("\n") + 1
            total += n
            print(f"{n:6d}  {rel}")
        except Exception as exc:  # 单文件失败不影响整批
            failures.append((str(rel), str(exc)))
            print(f"  跳过  {rel}  ({exc})", file=sys.stderr)

    print(f"files={len(files)} ok={len(files) - len(failures)} total_lines={total}")
    if failures:
        print(f"失败 {len(failures)} 个：", file=sys.stderr)
        for rel, err in failures:
            print(f"  - {rel}: {err}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
