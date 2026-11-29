#!/usr/bin/env python3
"""Comprehensive automated verification suite for the Omnia repository."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

PICTOGRAPHIC_EMOJI_RE = re.compile(
    r"[\U0001F000-\U0001FAFF\U00002300-\U000023FF\U00002600-\U000027BF\U00002B00-\U00002BFF\U0000FE0F\U0000200D\U000020E3]"
)
ALLOWED_THIRD_PARTY_SYMBOLS = {"✓", "✗", "☐", "♪", "🄯"}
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
            REPO_ROOT / "GEMINI.md",
            REPO_ROOT / "CLAUDE.md",
            REPO_ROOT / "AGENTS.md",
            REPO_ROOT / ".github" / "copilot-instructions.md",
            REPO_ROOT / "skills" / "omnia" / "SKILL.md",
            REPO_ROOT / "skills" / "omnia" / "references" / "BUNDLED_SKILLS_INDEX.md",
            REPO_ROOT / "skills" / "craft-design" / "SKILL.md",
            REPO_ROOT / "skills" / "vibe-security" / "SKILL.md",
            REPO_ROOT / "skills" / "engineering-reliability" / "SKILL.md",
            REPO_ROOT / "skills" / "herk-edit-kit" / "SKILL.md",
        ] + list((REPO_ROOT / "skills" / "omnia" / "modules").glob("*.md"))
        docs_to_check += list((REPO_ROOT / ".agents" / "rules").glob("*.md"))
        docs_to_check += list((REPO_ROOT / ".claude" / "rules").glob("*.md"))
        docs_to_check += list((REPO_ROOT / ".cursor" / "rules").glob("*.mdc"))
        docs_to_check += list((REPO_ROOT / ".windsurf" / "rules").glob("*.md"))
        docs_to_check += list((REPO_ROOT / ".github" / "instructions").glob("*.instructions.md"))

        for doc in docs_to_check:
            text = doc.read_text(encoding="utf-8")
            stripped = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
            stripped = re.sub(r"`[^`\n]+`", "", stripped)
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

        claude_rules = {p.name for p in (REPO_ROOT / ".claude" / "rules").glob("*.md")}
        self.assertTrue({"omnia-core.md", "omnia-frontend.md", "omnia-backend-security.md", "omnia-data-ai.md", "omnia-mobile-desktop.md"}.issubset(claude_rules))
        for p in (REPO_ROOT / ".claude" / "rules").glob("*.md"):
            if p.name != "omnia-core.md":
                meta = yaml.safe_load(FRONTMATTER_RE.match(p.read_text(encoding="utf-8")).group(1))
                self.assertIn("paths", meta, p.name)

        for p in (REPO_ROOT / ".github" / "instructions").glob("*.instructions.md"):
            meta = yaml.safe_load(FRONTMATTER_RE.match(p.read_text(encoding="utf-8")).group(1))
            self.assertIn("applyTo", meta, p.name)

    def test_extracted_code_snippets_syntax_and_runtime(self):
        import ast
        import json

        docs = [
            REPO_ROOT / "skills" / "craft-design" / "SKILL.md",
            REPO_ROOT / "skills" / "vibe-security" / "SKILL.md",
            REPO_ROOT / "skills" / "engineering-reliability" / "SKILL.md",
        ] + sorted((REPO_ROOT / "skills" / "omnia" / "modules").glob("*.md"))

        fence_re = re.compile(r"```([a-zA-Z0-9_-]*)\n(.*?)```", re.DOTALL)
        for doc in docs:
            txt = doc.read_text(encoding="utf-8")
            for idx, (lang, code) in enumerate(fence_re.findall(txt), 1):
                lang_l = lang.lower()
                if lang_l == "python":
                    ast.parse(code, filename=f"{doc.name}#{idx}")
                elif lang_l == "json":
                    json.loads(code)

        # Actually extract and execute real recipes from markdown files via Node stripTypeScriptTypes
        node_runner = r"""
        const assert = require("node:assert/strict");
        const fs = require("node:fs");
        const path = require("node:path");
        const { stripTypeScriptTypes } = require("node:module");

        const repoRoot = process.argv[1];
        function extractFences(relPath, lang = "ts") {
          const txt = fs.readFileSync(path.join(repoRoot, relPath), "utf8");
          const re = new RegExp("```" + lang + "\\r?\\n([\\s\\S]*?)```", "g");
          const out = [];
          let m;
          while ((m = re.exec(txt)) !== null) out.push(m[1]);
          return out;
        }
        function compileSnippet(tsCode) {
          const cleaned = tsCode
            .replace(/^\s*import\s+[^;]+;\s*$/gm, "")
            .replace(/\bexport\s+(?=(const|function|class|async)\b)/g, "");
          return stripTypeScriptTypes(cleaned);
        }
        function evalTs(tsCode, globals, names) {
          const js = compileSnippet(tsCode) + "\nreturn { " + names.join(", ") + " };";
          const keys = Object.keys(globals);
          return new Function(...keys, js)(...keys.map((k) => globals[k]));
        }

        // 1. Real skills/engineering-reliability/SKILL.md snippets
        const erBlocks = extractFences("skills/engineering-reliability/SKILL.md", "ts");
        const dateBlock = erBlocks.find((b) => b.includes("parseSafeDate"));
        const winSanitizeBlock = erBlocks.find((b) => b.includes("sanitizeFilename"));
        const moneyBlock = erBlocks.find((b) => b.includes("MonetaryMath"));
        assert.ok(dateBlock && winSanitizeBlock && moneyBlock, "Expected blocks missing");

        const er = evalTs(
          dateBlock + "\n" + winSanitizeBlock + "\n" + moneyBlock,
          {},
          ["parseSafeDate", "sanitizeFilename", "MonetaryMath"]
        );

        assert.equal(er.MonetaryMath.toCents(1.005), 101);
        assert.equal(er.MonetaryMath.toCents("1.005"), 101);
        assert.equal(er.MonetaryMath.toCents("-1.005"), -101);
        assert.equal(er.MonetaryMath.applyDiscountBps(1000, 1500), 850);
        assert.throws(() => er.MonetaryMath.add(Number.MAX_SAFE_INTEGER, 1));

        assert.equal(er.parseSafeDate("2025-02-28").toISOString(), "2025-02-28T00:00:00.000Z");
        assert.equal(er.parseSafeDate("0050-01-01").getUTCFullYear(), 50);
        assert.throws(() => er.parseSafeDate("2025-02-30"));
        assert.throws(() => er.parseSafeDate("01/02/2025"));
        assert.throws(() => er.parseSafeDate("2025-01-02 10:00:00"));
        assert.throws(() => er.parseSafeDate("2025-01-15T12:00:00+99:99"));

        assert.equal(er.sanitizeFilename("CON"), "safe_CON");
        assert.equal(er.sanitizeFilename("CON.txt"), "safe_CON.txt");
        assert.equal(er.sanitizeFilename("CON/foo"), "CON_foo");
        assert.equal(er.sanitizeFilename("CON."), "safe_CON");
        assert.equal(er.sanitizeFilename("con.tar.gz"), "safe_con.tar.gz");
        assert.equal(er.sanitizeFilename("nul .txt"), "safe_nul .txt");
        assert.equal(er.sanitizeFilename("report."), "report");
        assert.equal(er.sanitizeFilename(".."), "file");
        assert.equal(er.sanitizeFilename("a<b>c:d"), "a_b_c_d");

        // 2. Real skills/vibe-security/SKILL.md SafeHttpsUrlSchema predicate
        const vsBlocks = extractFences("skills/vibe-security/SKILL.md", "ts");
        const ssrfBlock = vsBlocks.find((b) => b.includes("SafeHttpsUrlSchema"));
        assert.ok(ssrfBlock);
        const refineMatch = ssrfBlock.match(/\.refine\((\(raw\)\s*=>\s*\{[\s\S]*?\})\s*,/);
        assert.ok(refineMatch, "SafeHttpsUrlSchema refine callback missing");
        const isSafeHttpsUrl = new Function("isIP", "return (" + refineMatch[1] + ");")(require("node:net").isIP);
        for (const bad of [
          "http://example.com/a.png",
          "https://user:pass@example.com/a.png",
          "https://localhost/a.png",
          "https://localhost./a.png",
          "https://metadata.google.internal./",
          "https://127.0.0.1/",
          "https://[::1]/",
          "https://[::ffff:169.254.169.254]/",
        ]) {
          assert.equal(isSafeHttpsUrl(bad), false, "Should reject SSRF URL: " + bad);
        }
        assert.equal(isSafeHttpsUrl("https://cdn.example.com/avatar.png"), true);

        // 3. Real skills/omnia/modules/app-security.md SSRF IP & constantTimeEqual
        const asBlocks = extractFences("skills/omnia/modules/app-security.md", "ts");
        const ipBlock = asBlocks.find((b) => b.includes("isPrivateOrReservedIp"));
        const ctBlock = asBlocks.find((b) => b.includes("constantTimeEqual"));
        assert.ok(ipBlock && ctBlock);
        const asMod = evalTs(
          ipBlock + "\n" + ctBlock,
          {
            dns: require("node:dns/promises"),
            crypto: require("node:crypto"),
            isIPv4: require("node:net").isIPv4,
            isIPv6: require("node:net").isIPv6,
          },
          ["isPrivateOrReservedIp", "assertSafeOutboundUrl", "constantTimeEqual"]
        );
        for (const priv of [
          "169.254.169.254", "::ffff:169.254.169.254", "::ffff:7f00:1", "[::1]",
          "fe80::1", "fe81::1", "febf::1234", "fc00::1", "198.18.0.1", "2001:db8::1", "ff02::1"
        ]) {
          assert.equal(asMod.isPrivateOrReservedIp(priv), true, "Should block private IP: " + priv);
        }
        assert.equal(asMod.isPrivateOrReservedIp("8.8.8.8"), false);
        assert.equal(asMod.isPrivateOrReservedIp("2606:4700:4700::1111"), false);
        assert.equal(asMod.constantTimeEqual("secret-token-1", "secret-token-1"), true);
        assert.equal(asMod.constantTimeEqual("secret-token-1", "secret"), false);

        // 4. Real skills/omnia/modules/financial-ledgers.md assertBalancedPerCurrency
        const flBlocks = extractFences("skills/omnia/modules/financial-ledgers.md", "ts");
        const balBlock = flBlocks.find((b) => b.includes("assertBalancedPerCurrency"));
        assert.ok(balBlock);
        const flMod = evalTs(balBlock, {}, ["assertBalancedPerCurrency"]);
        flMod.assertBalancedPerCurrency([
          { accountId: "a", currency: "USD", direction: "debit", amountCents: 500 },
          { accountId: "b", currency: "USD", direction: "credit", amountCents: 500 },
        ]);
        assert.throws(() => flMod.assertBalancedPerCurrency([
          { accountId: "a", currency: "USD", direction: "debit", amountCents: 500 },
          { accountId: "b", currency: "EUR", direction: "credit", amountCents: 500 },
        ]));

        // 5. Real skills/omnia/modules/performance-caching.md XFetch shouldEarlyRefresh
        const pcBlocks = extractFences("skills/omnia/modules/performance-caching.md", "ts");
        const xfBlock = pcBlocks.find((b) => b.includes("shouldEarlyRefresh"));
        assert.ok(xfBlock);
        const pcMod = evalTs(
          xfBlock,
          { crypto: require("node:crypto"), cacheStore: { get: async () => null, set: async () => {} } },
          ["shouldEarlyRefresh", "buildScopedKey", "getCachedWithStampedeProtection"]
        );
        assert.equal(typeof pcMod.shouldEarlyRefresh, "function");
        assert.equal(
          pcMod.buildScopedKey({ namespace: "p", tenantId: "t1", host: "a.com", locale: "en", authTier: "pro", resourceId: "1" })
            !== pcMod.buildScopedKey({ namespace: "p", tenantId: "t2", host: "a.com", locale: "en", authTier: "pro", resourceId: "1" }),
          true
        );
        """
        res = subprocess.run(["node", "-e", node_runner, str(REPO_ROOT)], capture_output=True, text=True)
        self.assertEqual(0, res.returncode, res.stdout + "\n" + res.stderr)

    def test_generators_run_cleanly(self):
        r1 = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "build_indexes.py")], capture_output=True, text=True)
        self.assertEqual(0, r1.returncode, r1.stderr)
        r2 = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "build_adapters.py")], capture_output=True, text=True)
        self.assertEqual(0, r2.returncode, r2.stderr)

    def test_powershell_installer_isolated(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home_dir = tmp_path / "my home"
            proj_dir = tmp_path / "my project"
            home_dir.mkdir()
            proj_dir.mkdir()

            # Pre-seed stale obsolete file + unrelated custom user skill to verify clean upgrade & custom preservation
            stale_file = home_dir / ".gemini" / "config" / "skills" / "omnia" / "references" / "ALL_460_SKILLS_INDEX.md"
            stale_file.parent.mkdir(parents=True)
            stale_file.write_text("stale", encoding="utf-8")
            custom_skill = home_dir / ".gemini" / "config" / "skills" / "my-custom-skill" / "SKILL.md"
            custom_skill.parent.mkdir(parents=True)
            custom_skill.write_text("---\nname: my-custom-skill\ndescription: custom\n---\n", encoding="utf-8")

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
            self.assertFalse(stale_file.exists(), "Upgrade must remove obsolete stale files inside Omnia skills")
            self.assertTrue(custom_skill.is_file(), "Unrelated user custom skills must be preserved")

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

            # Test unquoted comma-separated targets via PowerShell -Command (where PS passes Object[])
            r_unquoted = subprocess.run(
                [
                    "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-Command",
                    f"& '{REPO_ROOT / 'install.ps1'}' --target claude,cursor,windsurf,copilot,gemini-cli --scope project --project-dir '{proj_dir}' --home-dir '{home_dir}'",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r_unquoted.returncode, r_unquoted.stdout + r_unquoted.stderr)
            self.assertTrue((proj_dir / "CLAUDE.md").is_file())
            self.assertTrue((proj_dir / ".claude" / "rules" / "omnia-mobile-desktop.md").is_file())
            self.assertTrue((proj_dir / ".cursor" / "rules" / "omnia-core.mdc").is_file())
            self.assertTrue((proj_dir / ".windsurf" / "rules" / "omnia-core.md").is_file())
            self.assertTrue((proj_dir / ".github" / "copilot-instructions.md").is_file())
            self.assertFalse((proj_dir / ".cursor" / "rules" / "omnia-core.mdc").read_bytes().startswith(b"\xef\xbb\xbf"))

            # Reject empty targets and self-targeting --scope project on REPO_ROOT cleanly
            r_empty = subprocess.run(
                [
                    "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(REPO_ROOT / "install.ps1"),
                    "--target", ",", "--dry-run",
                ],
                capture_output=True, text=True,
            )
            self.assertNotEqual(0, r_empty.returncode)
            r_self_ps = subprocess.run(
                [
                    "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(REPO_ROOT / "install.ps1"),
                    "--target", "codex", "--scope", "project", "--project-dir", str(REPO_ROOT),
                ],
                capture_output=True, text=True,
            )
            self.assertNotEqual(0, r_self_ps.returncode)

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

        r_empty = subprocess.run([bash_exe, sh_path, "--target", ",", "--dry-run"], capture_output=True, text=True)
        self.assertNotEqual(0, r_empty.returncode)

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            home_dir = tmp_path / "my home"
            proj_dir = tmp_path / "my proj"
            home_dir.mkdir()
            proj_dir.mkdir()

            stale_file = home_dir / ".gemini" / "config" / "skills" / "omnia" / "references" / "ALL_460_SKILLS_INDEX.md"
            stale_file.parent.mkdir(parents=True)
            stale_file.write_text("stale", encoding="utf-8")
            custom_skill = home_dir / ".gemini" / "config" / "skills" / "my-custom-skill" / "SKILL.md"
            custom_skill.parent.mkdir(parents=True)
            custom_skill.write_text("---\nname: my-custom-skill\ndescription: custom\n---\n", encoding="utf-8")

            r_exec = subprocess.run(
                [
                    bash_exe, sh_path,
                    "--target", "antigravity", "--scope", "global", "--home-dir", home_dir.as_posix() + "/",
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r_exec.returncode, r_exec.stdout + r_exec.stderr)
            self.assertTrue((home_dir / ".gemini" / "config" / "GEMINI.md").is_file())
            self.assertFalse((home_dir / ".gemini" / "GEMINI.md").exists())
            self.assertFalse(stale_file.exists())
            self.assertTrue(custom_skill.is_file())

            # Rapid double/triple run on devin should create separate timestamp-pid backup dirs without nesting
            for _ in range(3):
                r_dev = subprocess.run(
                    [
                        bash_exe, sh_path,
                        "--target", "devin", "--scope", "project", "--project-dir", proj_dir.as_posix() + "/",
                    ],
                    capture_output=True, text=True,
                )
                self.assertEqual(0, r_dev.returncode, r_dev.stdout + r_dev.stderr)
            self.assertEqual(2, len(list((proj_dir / ".omnia-backups").iterdir())))

            r_proj = subprocess.run(
                [
                    bash_exe, sh_path,
                    "--target", "claude,cursor,windsurf,copilot",
                    "--scope", "project", "--project-dir", proj_dir.as_posix(), "--home-dir", home_dir.as_posix(),
                ],
                capture_output=True, text=True,
            )
            self.assertEqual(0, r_proj.returncode, r_proj.stdout + r_proj.stderr)
            self.assertTrue((proj_dir / ".claude" / "rules" / "omnia-mobile-desktop.md").is_file())
            self.assertTrue((proj_dir / ".cursor" / "rules" / "omnia-core.mdc").is_file())
            self.assertTrue((proj_dir / ".windsurf" / "rules" / "omnia-core.md").is_file())
            self.assertTrue((proj_dir / ".github" / "copilot-instructions.md").is_file())

            # Self-target guard inside repo root refuses cleanly without polluting REPO_ROOT
            r_self = subprocess.run(
                [
                    bash_exe, sh_path,
                    "--target", "codex", "--scope", "project", "--project-dir", REPO_ROOT.as_posix(),
                ],
                capture_output=True, text=True,
            )
            self.assertNotEqual(0, r_self.returncode)
            self.assertFalse((REPO_ROOT / ".agents" / "skills").exists())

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
            r = subprocess.run([sys.executable, str(test_file)], capture_output=True, text=True)
            self.assertEqual(0, r.returncode, f"{test_file.name} failed:\n{r.stderr}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
