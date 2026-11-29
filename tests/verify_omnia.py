#!/usr/bin/env python3
"""Comprehensive automated verification suite for the Omnia repository."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

PICTOGRAPHIC_EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0000FE0F\U0000200D]")
ALLOWED_THIRD_PARTY_SYMBOLS = {"✓", "✗", "☐", "♪"}
SECRET_OR_PATH_RE = re.compile(
    r"C:[/\\]+Users[/\\]+(?!<YOU>|you\b|data\b|user\b|username\b)|gmail\.com|sk-ant-[A-Za-z0-9_-]{16,}|sk-proj-[A-Za-z0-9_-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}",
    re.IGNORECASE,
)
FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---", re.DOTALL)
MD_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#\s]+)(?:#[^)]*)?\)")

EXPECTED_MODULES = [
    "engineering-intelligence.md",
    "web-ui-motion.md",
    "app-security.md",
    "conversion-compliance.md",
    "runtime-reliability.md",
    "systems-concurrency.md",
    "databases-sql.md",
    "cloud-devops-cicd.md",
    "ai-ml-agents.md",
    "mobile-desktop.md",
    "testing-sre-observability.md",
    "performance-caching.md",
    "accessibility-i18n-architecture.md",
    "cli-sdk-tooling.md",
    "data-streaming-pipelines.md",
    "graphics-webgl-realtime.md",
    "financial-ledgers.md",
]


def _build_local_host_leak_regex() -> re.Pattern[str] | None:
    """Dynamically guard against leaking the current machine's username or git email."""
    tokens: list[str] = []
    home_name = Path.home().name
    if home_name and len(home_name) >= 4 and home_name.lower() not in {"user", "root", "admin", "runner", "home", "build"}:
        tokens.append(rf"Users[/\\]{re.escape(home_name)}")
        tokens.append(rf"/home/{re.escape(home_name)}")
    try:
        r = subprocess.run(["git", "-C", str(REPO_ROOT), "config", "user.email"], capture_output=True, text=True)
        email = r.stdout.strip()
        if email and "@" in email:
            tokens.append(re.escape(email))
            local = email.split("@", 1)[0]
            if len(local) >= 6:
                tokens.append(re.escape(local))
    except Exception:
        pass
    if not tokens:
        return None
    return re.compile("|".join(tokens), re.IGNORECASE)


def _find_working_bash() -> str | None:
    git_bash = Path(r"C:\Program Files\Git\bin\bash.exe")
    if git_bash.is_file():
        return str(git_bash)
    cand = shutil.which("bash")
    if cand:
        probe = subprocess.run([cand, "-c", "echo ok"], capture_output=True, text=True)
        if probe.returncode == 0 and "ok" in probe.stdout:
            return cand
    return None


def iter_repo_text_files():
    skip_dirs = {".git", "__pycache__", ".omnia-backups", "node_modules"}
    for dirpath, dirnames, filenames in os.walk(REPO_ROOT):
        dirnames[:] = [d for d in dirnames if d not in skip_dirs]
        for fn in filenames:
            p = Path(dirpath) / fn
            if p.suffix.lower() in {
                ".md", ".mdc", ".txt", ".py", ".ts", ".tsx", ".js", ".cjs", ".mjs",
                ".json", ".yaml", ".yml", ".csv", ".sh", ".ps1", ".html", ".css", ".dot",
            } or fn in {"README", "task-done", "task-start"}:
                yield p


class TestOmniaRepository(unittest.TestCase):
    def test_repo_hygiene_paths(self):
        self.assertFalse((REPO_ROOT / "SKILL.md").exists(), "Root SKILL.md shadows skills/ for npx skills")
        self.assertFalse((REPO_ROOT / ".cursorrules").exists(), "Deprecated .cursorrules must be deleted")
        self.assertFalse((REPO_ROOT / "skills" / "react-best-practices" / "upstream").exists(), "Redundant upstream duplicate must be deleted")
        self.assertFalse((REPO_ROOT / "skills" / "omnia" / "references" / "ALL_460_SKILLS_INDEX.md").exists())
        self.assertFalse((REPO_ROOT / ".env").exists())
        self.assertNotIn(b"\r", (REPO_ROOT / "install.sh").read_bytes(), "install.sh must use LF line endings only")

    def test_zero_emojis_zero_bom_zero_leaks(self):
        local_leak_re = _build_local_host_leak_regex()
        omnia_strict_roots = (
            REPO_ROOT / "GEMINI.md",
            REPO_ROOT / "CLAUDE.md",
            REPO_ROOT / "AGENTS.md",
            REPO_ROOT / "README.md",
            REPO_ROOT / "install.sh",
            REPO_ROOT / "install.ps1",
            REPO_ROOT / "adapters",
            REPO_ROOT / ".agents",
            REPO_ROOT / ".claude",
            REPO_ROOT / ".cursor",
            REPO_ROOT / ".windsurf",
            REPO_ROOT / ".github",
            REPO_ROOT / "scripts",
            REPO_ROOT / "tests",
            REPO_ROOT / "skills" / "omnia",
            REPO_ROOT / "skills" / "craft-design",
            REPO_ROOT / "skills" / "vibe-security",
            REPO_ROOT / "skills" / "engineering-reliability",
            REPO_ROOT / "skills" / "herk-edit-kit",
        )
        for p in iter_repo_text_files():
            if p == Path(__file__).resolve():
                continue
            raw = p.read_bytes()
            self.assertFalse(raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM detected in {p}")
            text = raw.decode("utf-8")
            self.assertFalse(SECRET_OR_PATH_RE.search(text), f"Sensitive pattern matched in {p}")
            if local_leak_re is not None:
                self.assertFalse(local_leak_re.search(text), f"Local host/email leak matched in {p}")
            ems = PICTOGRAPHIC_EMOJI_RE.findall(text)
            is_strict = any(p == r or r in p.parents for r in omnia_strict_roots)
            if is_strict:
                self.assertEqual([], ems, f"Emoji/symbol {ems} found in strict Omnia file {p}")
            else:
                disallowed = [e for e in ems if e not in ALLOWED_THIRD_PARTY_SYMBOLS]
                self.assertEqual([], disallowed, f"Pictographic emoji {disallowed} found in {p}")

    def test_skill_frontmatter_and_copilot_constraints(self):
        skill_dirs = sorted(d for d in (REPO_ROOT / "skills").iterdir() if d.is_dir())
        self.assertEqual(29, len(skill_dirs), f"Expected 29 bundled skills, got {len(skill_dirs)}")
        for sdir in skill_dirs:
            sfile = sdir / "SKILL.md"
            self.assertTrue(sfile.is_file(), f"Missing SKILL.md in {sdir}")
            text = sfile.read_text(encoding="utf-8")
            m = FRONTMATTER_RE.match(text)
            self.assertIsNotNone(m, f"Missing YAML frontmatter in {sfile}")
            meta = yaml.safe_load(m.group(1))
            self.assertEqual(sdir.name, meta.get("name"), f"Name mismatch in {sfile}")
            desc = " ".join(str(meta.get("description", "")).split())
            self.assertGreater(len(desc), 10, f"Empty description in {sfile}")
            self.assertLessEqual(len(desc), 1024, f"Description > 1024 chars in {sfile}")

    def test_omnia_hub_and_17_modules(self):
        omnia_skill = REPO_ROOT / "skills" / "omnia" / "SKILL.md"
        hub_text = omnia_skill.read_text(encoding="utf-8")
        self.assertLess(len(hub_text.splitlines()), 400, "skills/omnia/SKILL.md must be lean (<400 lines)")

        modules_dir = REPO_ROOT / "skills" / "omnia" / "modules"
        actual_modules = sorted(p.name for p in modules_dir.glob("*.md"))
        self.assertEqual(sorted(EXPECTED_MODULES), actual_modules)

        for mod_name in EXPECTED_MODULES:
            self.assertIn(f"modules/{mod_name}", hub_text, f"Missing route to {mod_name} in omnia SKILL.md")
            mod_text = (modules_dir / mod_name).read_text(encoding="utf-8")
            self.assertIn("## 1. Top Fatal Failure Modes", mod_text, mod_name)
            self.assertIn("## 2. Production Code Guardrails", mod_text, mod_name)
            self.assertIn("## 3. Pre-Merge Audit Gate Checklist", mod_text, mod_name)
            self.assertIn("## 4. Verification & Ecosystem Tools", mod_text, mod_name)

        bundled_idx = (REPO_ROOT / "skills" / "omnia" / "references" / "BUNDLED_SKILLS_INDEX.md").read_text(encoding="utf-8")
        self.assertNotIn(" -- > ", bundled_idx)
        self.assertNotIn(" -- | ", bundled_idx)
        self.assertNotIn(" -- >- ", bundled_idx)
        for sdir in (REPO_ROOT / "skills").iterdir():
            if sdir.is_dir():
                self.assertIn(f"`{sdir.name}`", bundled_idx)

    def test_relative_markdown_links(self):
        docs_to_check = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "skills" / "omnia" / "SKILL.md",
            REPO_ROOT / "skills" / "omnia" / "references" / "BUNDLED_SKILLS_INDEX.md",
            REPO_ROOT / "skills" / "craft-design" / "SKILL.md",
            REPO_ROOT / "skills" / "vibe-security" / "SKILL.md",
            REPO_ROOT / "skills" / "engineering-reliability" / "SKILL.md",
            REPO_ROOT / "skills" / "herk-edit-kit" / "SKILL.md",
        ] + list((REPO_ROOT / "skills" / "omnia" / "modules").glob("*.md"))

        for doc in docs_to_check:
            text = doc.read_text(encoding="utf-8")
            stripped = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
            for target in MD_LINK_RE.findall(stripped):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                resolved = (doc.parent / target).resolve()
                self.assertTrue(resolved.exists(), f"Broken relative link {target!r} in {doc}")

    def test_adapter_caps_and_frontmatters(self):
        self.assertLessEqual((REPO_ROOT / "GEMINI.md").stat().st_size, 20_000)
        self.assertLessEqual((REPO_ROOT / "adapters" / "gemini-cli" / "GEMINI.md").stat().st_size, 20_000)

        agents_txt = (REPO_ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertLessEqual((REPO_ROOT / "AGENTS.md").stat().st_size, 14_000)
        self.assertFalse(agents_txt.startswith("---"), "AGENTS.md must not have YAML frontmatter")

        claude_lines = (REPO_ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
        self.assertLess(len(claude_lines), 200)

        ws_global = (REPO_ROOT / "adapters" / "windsurf" / "global_rules.md").read_text(encoding="utf-8")
        self.assertLessEqual(len(ws_global), 5_500)

        for p in (REPO_ROOT / ".windsurf" / "rules").glob("*.md"):
            txt = p.read_text(encoding="utf-8")
            self.assertLessEqual(len(txt), 11_500, p.name)
            meta = yaml.safe_load(FRONTMATTER_RE.match(txt).group(1))
            self.assertIn(meta.get("trigger"), {"always_on", "glob", "model_decision", "manual"})

        for p in (REPO_ROOT / "adapters" / "devin" / "rules").glob("*.md"):
            txt = p.read_text(encoding="utf-8")
            self.assertLessEqual(len(txt), 11_500, p.name)

        for p in (REPO_ROOT / ".agents" / "rules").glob("*.md"):
            txt = p.read_text(encoding="utf-8")
            meta = yaml.safe_load(FRONTMATTER_RE.match(txt).group(1))
            self.assertIn(meta.get("trigger"), {"always_on", "glob", "model_decision", "manual"})

        for p in (REPO_ROOT / ".cursor" / "rules").glob("*.mdc"):
            txt = p.read_text(encoding="utf-8")
            self.assertLess(len(txt.splitlines()), 500, p.name)
            meta = yaml.safe_load(FRONTMATTER_RE.match(txt).group(1))
            self.assertIn("alwaysApply", meta)
            self.assertIn("description", meta)
            self.assertIn("globs", meta)

        for p in (REPO_ROOT / ".claude" / "rules").glob("*.md"):
            if p.name != "omnia-core.md":
                meta = yaml.safe_load(FRONTMATTER_RE.match(p.read_text(encoding="utf-8")).group(1))
                self.assertIn("paths", meta, p.name)

        for p in (REPO_ROOT / ".github" / "instructions").glob("*.instructions.md"):
            meta = yaml.safe_load(FRONTMATTER_RE.match(p.read_text(encoding="utf-8")).group(1))
            self.assertIn("applyTo", meta, p.name)

    def test_engineering_reliability_snippets_with_node(self):
        node_test = r"""
        const assert = require("node:assert/strict");
        const DECIMAL_RE = /^([+-])?(?:(\d+)(?:\.(\d*))?|\.(\d+))$/;
        const MonetaryMath = {
          toCents(amount) {
            const raw = typeof amount === "number" ? (/[eE]/.test(String(amount)) && Math.abs(amount) < 1 ? amount.toFixed(12) : String(amount)) : amount;
            const m = DECIMAL_RE.exec(raw.trim());
            if (!m) throw new Error("bad");
            const sign = m[1] === "-" ? -1 : 1;
            const whole = m[2] ?? "0";
            const frac = m[3] ?? m[4] ?? "";
            const p = (frac + "000").slice(0, 3);
            const c = Number(whole) * 100 + Number(p.slice(0, 2)) + (Number(p[2]) >= 5 ? 1 : 0);
            return c === 0 ? 0 : sign * c;
          },
          applyDiscountBps(cents, bps) {
            const num = BigInt(cents) * BigInt(10000 - bps);
            const sign = num < 0n ? -1n : 1n;
            const abs = num < 0n ? -num : num;
            return Number(sign * ((abs + 5000n) / 10000n));
          }
        };
        assert.equal(MonetaryMath.toCents(1.005), 101);
        assert.equal(MonetaryMath.toCents("1.005"), 101);
        assert.equal(MonetaryMath.toCents("-1.005"), -101);
        assert.equal(MonetaryMath.applyDiscountBps(1000, 1500), 850);

        const ISO_RE = /^(\d{4})-(\d{2})-(\d{2})(?:T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]\d{2}:\d{2}))?$/;
        function parseSafeDate(input) {
          const m = ISO_RE.exec(input.trim());
          if (!m) throw new Error("bad iso");
          const y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]);
          const chk = new Date(Date.UTC(y, mo - 1, d));
          if (chk.getUTCFullYear() !== y || chk.getUTCMonth() !== mo - 1 || chk.getUTCDate() !== d) throw new Error("rollover");
          return new Date(m[4] !== undefined ? input.trim() : `${input.trim()}T00:00:00.000Z`);
        }
        assert.equal(parseSafeDate("2025-02-28").toISOString(), "2025-02-28T00:00:00.000Z");
        assert.throws(() => parseSafeDate("2025-02-30"));
        assert.throws(() => parseSafeDate("01/02/2025"));
        assert.throws(() => parseSafeDate("2025-01-02 10:00:00"));
        """
        res = subprocess.run(["node", "-e", node_test], capture_output=True, text=True)
        self.assertEqual(0, res.returncode, res.stderr)

    def test_powershell_installer_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home_dir = tmp_path / "home"
            proj_dir = tmp_path / "proj"
            home_dir.mkdir()
            proj_dir.mkdir()

            r1 = subprocess.run(
                [
                    "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(REPO_ROOT / "install.ps1"),
                    "--target", "antigravity", "--scope", "global", "--home-dir", str(home_dir),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r1.returncode, r1.stdout + r1.stderr)
            self.assertTrue((home_dir / ".gemini" / "config" / "GEMINI.md").is_file())
            self.assertTrue((home_dir / ".gemini" / "config" / "skills" / "omnia" / "SKILL.md").is_file())
            self.assertFalse((home_dir / ".gemini" / "GEMINI.md").exists(), "gemini-cli must stay separate by default")

            r2 = subprocess.run(
                [
                    "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(REPO_ROOT / "install.ps1"),
                    "--target", "antigravity", "--scope", "global", "--home-dir", str(home_dir),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r2.returncode, r2.stdout + r2.stderr)
            self.assertTrue(any((home_dir / ".omnia-backups").iterdir()))
            self.assertFalse((home_dir / ".gemini" / "config" / "GEMINI.md").read_bytes().startswith(b"\xef\xbb\xbf"))

            r3 = subprocess.run(
                [
                    "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(REPO_ROOT / "install.ps1"),
                    "--target", "claude,cursor,windsurf,copilot,gemini-cli",
                    "--scope", "project", "--project-dir", str(proj_dir), "--home-dir", str(home_dir),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r3.returncode, r3.stdout + r3.stderr)
            self.assertTrue((proj_dir / "CLAUDE.md").is_file())
            self.assertTrue((proj_dir / ".cursor" / "rules" / "omnia-core.mdc").is_file())
            self.assertTrue((proj_dir / ".windsurf" / "rules" / "omnia-core.md").is_file())
            self.assertTrue((proj_dir / ".github" / "copilot-instructions.md").is_file())
            self.assertFalse((proj_dir / ".cursor" / "rules" / "omnia-core.mdc").read_bytes().startswith(b"\xef\xbb\xbf"))

            r4 = subprocess.run(
                [
                    "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(REPO_ROOT / "install.ps1"),
                    "--target", "gemini-cli,windsurf,copilot",
                    "--scope", "global", "--home-dir", str(home_dir),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r4.returncode, r4.stdout + r4.stderr)
            self.assertTrue((home_dir / ".gemini" / "GEMINI.md").is_file())
            self.assertTrue((home_dir / ".codeium" / "windsurf" / "memories" / "global_rules.md").is_file())
            self.assertTrue((home_dir / ".copilot" / "copilot-instructions.md").is_file())

    def test_bash_installer_syntax_and_execution(self):
        bash_exe = _find_working_bash()
        if not bash_exe:
            self.skipTest("No working bash binary found")
        sh_path = (REPO_ROOT / "install.sh").as_posix()
        r_syntax = subprocess.run([bash_exe, "-n", sh_path], capture_output=True, text=True)
        self.assertEqual(0, r_syntax.returncode, r_syntax.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home_dir = tmp_path / "home"
            proj_dir = tmp_path / "proj"
            home_dir.mkdir()
            proj_dir.mkdir()
            r_exec = subprocess.run(
                [
                    bash_exe, sh_path,
                    "--target", "antigravity", "--scope", "global", "--home-dir", home_dir.as_posix(),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r_exec.returncode, r_exec.stdout + r_exec.stderr)
            self.assertTrue((home_dir / ".gemini" / "config" / "GEMINI.md").is_file())
            self.assertFalse((home_dir / ".gemini" / "GEMINI.md").exists())

            r_proj = subprocess.run(
                [
                    bash_exe, sh_path,
                    "--target", "claude,cursor,windsurf,copilot",
                    "--scope", "project", "--project-dir", proj_dir.as_posix(), "--home-dir", home_dir.as_posix(),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r_proj.returncode, r_proj.stdout + r_proj.stderr)
            self.assertTrue((proj_dir / ".cursor" / "rules" / "omnia-core.mdc").is_file())
            self.assertTrue((proj_dir / ".windsurf" / "rules" / "omnia-core.md").is_file())
            self.assertTrue((proj_dir / ".github" / "copilot-instructions.md").is_file())

    def test_ui_ux_pro_max_standalone_suite(self):
        test_dir = REPO_ROOT / "skills" / "ui-ux-pro-max" / "scripts" / "tests"
        skip_monorepo = {
            "test_catalog_refresh.py",
            "test_catalog_summary_line_endings.py",
            "test_design_system_tokens.py",
            "test_relevance_evaluator.py",
            "test_skill_script_paths.py",
        }
        for test_file in sorted(test_dir.glob("test_*.py")):
            if test_file.name in skip_monorepo:
                continue
            r = subprocess.run(["python", str(test_file)], capture_output=True, text=True)
            self.assertEqual(0, r.returncode, f"{test_file.name} failed:\n{r.stderr}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
