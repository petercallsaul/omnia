#!/usr/bin/env python3
"""Regenerate clean YAML-parsed skill indexes under skills/omnia/references/."""

from __future__ import annotations

import os
import re
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"
REFS_DIR = SKILLS_DIR / "omnia" / "references"

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---", re.DOTALL)
MIRROR_SEGMENTS = ("/upstream/", "/skills-figquery/", "/agent-plugin/", "/codex/", "/packaging/mcp/")


def parse_skill_frontmatter(skill_md: Path) -> tuple[str, str]:
    text = skill_md.read_text(encoding="utf-8")
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"Missing YAML frontmatter in {skill_md}")
    meta = yaml.safe_load(match.group(1))
    if not isinstance(meta, dict):
        raise ValueError(f"Invalid YAML mapping in {skill_md}")
    name = " ".join(str(meta.get("name", "")).split())
    desc = " ".join(str(meta.get("description", "")).split())
    if not name or not desc:
        raise ValueError(f"Empty name/description in {skill_md}")
    return name, desc


def clean_text_for_markdown(text: str) -> str:
    # Escape pipes for markdown tables if ever placed in tables; normalize whitespace
    return " ".join(text.split())


def build_bundled_index() -> str:
    entries = []
    for entry in sorted(SKILLS_DIR.iterdir(), key=lambda p: p.name.lower()):
        if not entry.is_dir():
            continue
        skill_md = entry / "SKILL.md"
        if not skill_md.is_file():
            continue
        name, desc = parse_skill_frontmatter(skill_md)
        if name != entry.name:
            raise ValueError(f"Skill name {name!r} does not match directory {entry.name!r}")
        if len(desc) > 1024:
            raise ValueError(f"Description exceeds 1024 chars in {skill_md} ({len(desc)} chars)")
        entries.append((entry.name, clean_text_for_markdown(desc), f"../../{entry.name}/SKILL.md"))

    lines = [
        f"# Omnia Portable Bundled Skills Index ({len(entries)} Skills)",
        "",
        "Every skill listed below ships inside `skills/` and is portable across Antigravity, Claude Code, Codex, Cursor, Windsurf, Copilot, and `npx skills`.",
        "",
    ]
    for idx, (name, desc, rel_path) in enumerate(entries, start=1):
        lines.append(f"{idx}. **`{name}`** ([SKILL.md]({rel_path})) -- {desc}")
    lines.append("")
    return "\n".join(lines)


def build_antigravity_plugin_index() -> str | None:
    home = Path.home()
    builtin_dir = home / ".gemini" / "antigravity" / "builtin" / "skills"
    plugins_dir = home / ".gemini" / "config" / "plugins"
    if not builtin_dir.is_dir() and not plugins_dir.is_dir():
        return None

    builtin_entries = []
    if builtin_dir.is_dir():
        for skill_md in sorted(builtin_dir.rglob("SKILL.md"), key=lambda p: str(p).lower()):
            rel = skill_md.relative_to(builtin_dir).as_posix()
            name, desc = parse_skill_frontmatter(skill_md)
            builtin_entries.append((name, clean_text_for_markdown(desc), f"<builtin-skills>/{rel}"))

    plugin_entries = []
    if plugins_dir.is_dir():
        for skill_md in sorted(plugins_dir.rglob("SKILL.md"), key=lambda p: str(p).lower()):
            rel = skill_md.relative_to(plugins_dir).as_posix()
            rel_check = "/" + rel
            if any(seg in rel_check for seg in MIRROR_SEGMENTS):
                continue
            plugin_name = rel.split("/")[0]
            name, desc = parse_skill_frontmatter(skill_md)
            plugin_entries.append((plugin_name, name, clean_text_for_markdown(desc), f"<plugin-skills>/{rel}"))

    lines = [
        f"# Optional Antigravity Built-in & Plugin Skills Catalog ({len(builtin_entries) + len(plugin_entries)} Canonical Skills)",
        "",
        "Reference catalog for environments running Google Antigravity with local built-in skills and installed plugins.",
        "Paths use portable `<builtin-skills>/` and `<plugin-skills>/` placeholders without host-specific usernames.",
        "",
        f"## Built-in Antigravity Skills ({len(builtin_entries)})",
        "",
    ]
    for idx, (name, desc, path_str) in enumerate(builtin_entries, start=1):
        lines.append(f"{idx}. **`{name}`** (`{path_str}`) -- {desc}")

    lines.extend([
        "",
        f"## Installed Plugin Skills ({len(plugin_entries)} Canonical)",
        "",
    ])
    for idx, (plugin, name, desc, path_str) in enumerate(plugin_entries, start=1):
        lines.append(f"{idx}. **[{plugin}] `{name}`** (`{path_str}`) -- {desc}")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    REFS_DIR.mkdir(parents=True, exist_ok=True)
    bundled_md = build_bundled_index()
    (REFS_DIR / "BUNDLED_SKILLS_INDEX.md").write_text(bundled_md, encoding="utf-8", newline="\n")

    plugin_md = build_antigravity_plugin_index()
    if plugin_md is not None:
        (REFS_DIR / "ANTIGRAVITY_PLUGIN_SKILLS.md").write_text(plugin_md, encoding="utf-8", newline="\n")

    old_index = REFS_DIR / "ALL_460_SKILLS_INDEX.md"
    if old_index.exists():
        old_index.unlink()

    print("Generated clean reference indexes in", REFS_DIR)


if __name__ == "__main__":
    main()
