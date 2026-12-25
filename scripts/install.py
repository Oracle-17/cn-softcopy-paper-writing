#!/usr/bin/env python3
"""把本技能安装到各支持 Agent Skills 的宿主目录。

用法：
  python scripts/install.py --target all
  python scripts/install.py --target claude,codex --force

说明：
- 目标目录 = 宿主技能根目录 / <技能名>，技能名取自 SKILL.md 的 name 字段
- 已存在同名目录时会跳过，加 --force 覆盖
- 只复制技能文件，自动排除 .git / .workbuddy / __pycache__ 等无关目录
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
IGNORE = shutil.ignore_patterns(
    ".git", ".workbuddy", ".tmp_test", "__pycache__", "*.pyc", "*.pyo",
    ".venv", "venv", "output", "*.tmp", ".DS_Store", "Thumbs.db",
)

# target 名称 -> 宿主个人级技能根目录
TARGETS = {
    "claude": Path.home() / ".claude" / "skills",          # Claude Code
    "codex": Path.home() / ".agents" / "skills",           # OpenAI Codex 官方目录（通用 .agents 标准）
    "codex-legacy": Path.home() / ".codex" / "skills",     # 旧版 Codex / DSH 扫描目录
    "gemini": Path.home() / ".gemini" / "skills",          # Gemini CLI
    "opencode": Path.home() / ".config" / "opencode" / "skills",  # OpenCode
    "copilot": Path.home() / ".copilot" / "skills",        # GitHub Copilot CLI
    "workbuddy": Path.home() / ".workbuddy" / "skills",    # WorkBuddy
}
DEFAULT_TARGETS = ["claude", "codex", "gemini", "opencode", "copilot", "workbuddy"]


def skill_name() -> str:
    text = (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8")
    m = re.search(r"^name:\s*([a-z0-9-]+)\s*$", text, re.M)
    return m.group(1) if m else SKILL_ROOT.name


def install(target: str, name: str, force: bool) -> bool:
    root = TARGETS[target]
    dest = root / name
    if dest.resolve() == SKILL_ROOT.resolve():
        print(f"  {target:13s} 源目录与目标相同，跳过（{dest}）")
        return True
    # 目标位于源目录内（或包含源目录）时拒绝，避免递归复制 / 误删源文件
    if SKILL_ROOT.resolve() in dest.resolve().parents or dest.resolve() in SKILL_ROOT.resolve().parents:
        print(f"  {target:13s} 目标与源目录互相包含，跳过（{dest}）")
        return True
    if dest.exists() and not force:
        print(f"  {target:13s} 已存在，跳过（{dest}）；加 --force 可覆盖")
        return True
    try:
        if dest.exists():
            shutil.rmtree(dest)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(SKILL_ROOT, dest, ignore=IGNORE)
        print(f"  {target:13s} ✓ {dest}")
        return True
    except Exception as exc:
        print(f"  {target:13s} ✗ {dest}：{exc}", file=sys.stderr)
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="安装技能到多个宿主目录（Agent Skills 标准）")
    ap.add_argument("--target", default="claude,codex",
                    help="逗号分隔：claude,codex,codex-legacy,gemini,opencode,copilot,workbuddy 或 all")
    ap.add_argument("--force", action="store_true", help="目标已存在时覆盖")
    ap.add_argument("--list", action="store_true", help="仅列出各宿主目录，不复制")
    a = ap.parse_args()

    name = skill_name()
    if a.list:
        for k, v in TARGETS.items():
            print(f"{k:13s} {v / name}")
        return 0

    if a.target == "all":
        targets = DEFAULT_TARGETS
    else:
        targets = [t.strip() for t in a.target.split(",") if t.strip()]
    unknown = [t for t in targets if t not in TARGETS]
    if unknown:
        print(f"错误：未知 target {unknown}，可选：{', '.join(TARGETS)} 或 all", file=sys.stderr)
        return 2

    print(f"技能：{name}（源目录 {SKILL_ROOT}）")
    ok = True
    for t in targets:
        ok = install(t, name, a.force) and ok
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
