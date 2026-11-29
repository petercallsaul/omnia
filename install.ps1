<#
.SYNOPSIS
  Omnia cross-AI rules and skills installer for Windows (PowerShell 5.1+ compatible).

.DESCRIPTION
  Installs Omnia global or project-scoped rules, adapters, and skills for Antigravity,
  Gemini CLI, Claude Code, OpenAI Codex, Cursor, Windsurf, Devin, and GitHub Copilot.
  Writes all text/markdown/YAML files as UTF-8 without BOM, creates timestamped backups
  outside scanned rule/skill folders, avoids symlinks, and retries transient Windows file locks.

.EXAMPLE
  .\install.ps1 --target antigravity --scope global
  .\install.ps1 --target all --scope project --project-dir C:\path\to\repo
#>

$ErrorActionPreference = "Stop"

$Target = "antigravity"
$Scope = "global"
$ProjectDir = (Get-Location).Path
$HomeDir = $HOME
$DryRun = $false
$ShowHelp = $false

function Show-Usage {
    @"
Omnia Installer (Windows PowerShell)

Usage:
  .\install.ps1 [--target <targets>] [--scope <global|project>] [--project-dir <path>] [--home-dir <path>] [--dry-run] [--help]

Targets (single or comma-separated):
  antigravity   Google Antigravity (~/.gemini/config/GEMINI.md + skills/) [default]
  gemini-cli    Standalone Gemini CLI (~/.gemini/GEMINI.md + skills/)
  claude        Claude Code (~/.claude/CLAUDE.md + rules/ + skills/)
  codex         OpenAI Codex (~/.codex/AGENTS.md + ~/.agents/skills/)
  cursor        Cursor (.cursor/rules/*.mdc + skills/)
  windsurf      Windsurf (~/.codeium/windsurf/memories/global_rules.md + .windsurf/rules/)
  devin         Devin (.devin/rules/*.md)
  copilot       GitHub Copilot (.github/copilot-instructions.md + .github/instructions/ + ~/.copilot/)
  all           All targets above (including standalone gemini-cli)

Options:
  --scope       global (default) | project
  --project-dir Target workspace directory when --scope project (default: current directory)
  --home-dir    Override user home directory (useful for isolated testing)
  --dry-run     Print planned operations without writing files
  --help        Show this help message
"@
}

function Convert-ArgValueToString {
    param($RawVal)
    if ($RawVal -is [System.Array]) {
        return (($RawVal | ForEach-Object { [string]$_ }) -join ",")
    }
    return [string]$RawVal
}

$i = 0
while ($i -lt $args.Count) {
    $arg = [string]$args[$i]
    switch -Regex ($arg) {
        '^(-h|--help|-Help)$' {
            $ShowHelp = $true
            $i++
        }
        '^(--dry-run|-DryRun)$' {
            $DryRun = $true
            $i++
        }
        '^(--target|-Target)$' {
            if ($i + 1 -ge $args.Count) { throw "Missing value for $arg" }
            $Target = Convert-ArgValueToString $args[$i + 1]
            $i += 2
        }
        '^(--scope|-Scope)$' {
            if ($i + 1 -ge $args.Count) { throw "Missing value for $arg" }
            $Scope = (Convert-ArgValueToString $args[$i + 1]).ToLowerInvariant()
            $i += 2
        }
        '^(--project-dir|-ProjectDir)$' {
            if ($i + 1 -ge $args.Count) { throw "Missing value for $arg" }
            $ProjectDir = Convert-ArgValueToString $args[$i + 1]
            $i += 2
        }
        '^(--home-dir|-HomeDir)$' {
            if ($i + 1 -ge $args.Count) { throw "Missing value for $arg" }
            $HomeDir = Convert-ArgValueToString $args[$i + 1]
            $i += 2
        }
        default {
            throw "Unknown argument: $arg (use --help for usage)"
        }
    }
}

if ($ShowHelp) {
    Show-Usage
    exit 0
}

if ($Scope -notin @("global", "project")) {
    throw "Invalid --scope '$Scope'. Expected 'global' or 'project'."
}

$RepoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$Timestamp = Get-Date -Format "yyyyMMddHHmmssfff"
$BackupBase = if ($Scope -eq "global") {
    Join-Path $HomeDir ".omnia-backups"
} else {
    Join-Path $ProjectDir ".omnia-backups"
}
$BackupRoot = Join-Path $BackupBase "${Timestamp}-$PID"
$suffix = 1
while (Test-Path -LiteralPath $BackupRoot) {
    $BackupRoot = Join-Path $BackupBase "${Timestamp}-$PID-$suffix"
    $suffix++
}

$Utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$Rng = New-Object System.Random
$TextExtensions = @(".md", ".mdc", ".txt", ".yaml", ".yml", ".json", ".sh", ".ps1", ".py", ".ts", ".tsx", ".js", ".jsx", ".css", ".html", ".csv", ".dot")

function Invoke-WithRetry {
    param(
        [scriptblock]$Action,
        [int]$MaxRetries = 5,
        [int]$BaseDelayMs = 150
    )
    for ($attempt = 1; $attempt -le $MaxRetries; $attempt++) {
        try {
            & $Action
            return
        } catch [System.IO.IOException], [System.UnauthorizedAccessException] {
            if ($attempt -ge $MaxRetries) {
                throw
            }
            $jitter = $Rng.Next(0, 60)
            $sleepMs = [int]($BaseDelayMs * [Math]::Pow(2, $attempt - 1) + $jitter)
            Start-Sleep -Milliseconds $sleepMs
        }
    }
}

function Test-SameResolvedPath {
    param([string]$PathA, [string]$PathB)
    $normA = [System.IO.Path]::GetFullPath($PathA).TrimEnd('\', '/')
    $normB = [System.IO.Path]::GetFullPath($PathB).TrimEnd('\', '/')
    return [string]::Equals($normA, $normB, [System.StringComparison]::OrdinalIgnoreCase)
}

if ($Scope -eq "project" -and (Test-SameResolvedPath -PathA $ProjectDir -PathB $RepoRoot)) {
    throw "Refusing --scope project targeting the Omnia source repository itself ($RepoRoot). Pass a target workspace via --project-dir."
}

function Backup-ExistingPath {
    param([string]$DestPath)
    if (-not (Test-Path -LiteralPath $DestPath)) {
        return
    }
    $BaseRoot = if ($Scope -eq "global") { $HomeDir } else { $ProjectDir }
    $FullDest = [System.IO.Path]::GetFullPath($DestPath)
    $FullBase = [System.IO.Path]::GetFullPath($BaseRoot).TrimEnd('\', '/')
    $Rel = if ($FullDest.StartsWith($FullBase, [System.StringComparison]::OrdinalIgnoreCase)) {
        $FullDest.Substring($FullBase.Length).TrimStart('\', '/')
    } else {
        Split-Path -Leaf $FullDest
    }
    $BackupDest = Join-Path $BackupRoot $Rel
    if ($DryRun) {
        Write-Host "[DRY-RUN] Backup $DestPath -> $BackupDest"
        return
    }
    if (Test-Path -LiteralPath $BackupDest) {
        return
    }
    $BackupParent = Split-Path -Parent $BackupDest
    if (-not (Test-Path -LiteralPath $BackupParent)) {
        New-Item -ItemType Directory -Path $BackupParent -Force | Out-Null
    }
    Invoke-WithRetry {
        Copy-Item -LiteralPath $DestPath -Destination $BackupDest -Recurse -Force
    }
}

function Copy-FileUtf8NoBom {
    param(
        [string]$SrcFile,
        [string]$DestFile
    )
    if (-not (Test-Path -LiteralPath $SrcFile)) {
        throw "Source file missing: $SrcFile"
    }
    if (Test-SameResolvedPath -PathA $SrcFile -PathB $DestFile) {
        Write-Host "[SKIP] Source and destination are identical: $DestFile"
        return
    }
    if (Test-Path -LiteralPath $DestFile) {
        Backup-ExistingPath -DestPath $DestFile
    }
    if ($DryRun) {
        Write-Host "[DRY-RUN] Write $DestFile (from $SrcFile)"
        return
    }
    $DestParent = Split-Path -Parent $DestFile
    if (-not (Test-Path -LiteralPath $DestParent)) {
        New-Item -ItemType Directory -Path $DestParent -Force | Out-Null
    }
    $ext = [System.IO.Path]::GetExtension($SrcFile).ToLowerInvariant()
    Invoke-WithRetry {
        if ($TextExtensions -contains $ext) {
            $content = [System.IO.File]::ReadAllText($SrcFile, [System.Text.Encoding]::UTF8)
            [System.IO.File]::WriteAllText($DestFile, $content, $Utf8NoBom)
        } else {
            [System.IO.File]::Copy($SrcFile, $DestFile, $true)
        }
    }
    Write-Host "[OK] $DestFile"
}

function Copy-DirectoryClean {
    param(
        [string]$SrcDir,
        [string]$DestDir
    )
    if (-not (Test-Path -LiteralPath $SrcDir)) {
        throw "Source directory missing: $SrcDir"
    }
    if (Test-SameResolvedPath -PathA $SrcDir -PathB $DestDir) {
        Write-Host "[SKIP] Source and destination skills directory are identical: $DestDir"
        return
    }
    if (Test-Path -LiteralPath $DestDir) {
        Backup-ExistingPath -DestPath $DestDir
    }
    if ($DryRun) {
        Write-Host "[DRY-RUN] Sync directory $SrcDir -> $DestDir"
        return
    }
    if (-not (Test-Path -LiteralPath $DestDir)) {
        New-Item -ItemType Directory -Path $DestDir -Force | Out-Null
    }
    # Clean-replace each bundled skill directory individually so stale obsolete files are removed
    # while unrelated custom user skills in $DestDir remain preserved.
    $SkillDirs = Get-ChildItem -LiteralPath $SrcDir -Directory -Force
    foreach ($sd in $SkillDirs) {
        $destSkillDir = Join-Path $DestDir $sd.Name
        if (Test-Path -LiteralPath $destSkillDir) {
            Invoke-WithRetry {
                Remove-Item -LiteralPath $destSkillDir -Recurse -Force
            }
        }
    }
    $SrcFull = [System.IO.Path]::GetFullPath($SrcDir).TrimEnd('\', '/')
    $Files = Get-ChildItem -LiteralPath $SrcDir -Recurse -File -Force | Where-Object {
        $_.FullName -notmatch '(__pycache__|\.pyc$)'
    }
    foreach ($f in $Files) {
        $rel = $f.FullName.Substring($SrcFull.Length).TrimStart('\', '/')
        $destFile = Join-Path $DestDir $rel
        $destParent = Split-Path -Parent $destFile
        if (-not (Test-Path -LiteralPath $destParent)) {
            New-Item -ItemType Directory -Path $destParent -Force | Out-Null
        }
        $ext = $f.Extension.ToLowerInvariant()
        Invoke-WithRetry {
            if ($TextExtensions -contains $ext) {
                $content = [System.IO.File]::ReadAllText($f.FullName, [System.Text.Encoding]::UTF8)
                [System.IO.File]::WriteAllText($destFile, $content, $Utf8NoBom)
            } else {
                [System.IO.File]::Copy($f.FullName, $destFile, $true)
            }
        }
    }
    Write-Host "[OK] Synced skills to $DestDir"
}

function Copy-RuleDirectoryFiles {
    param(
        [string]$SrcDir,
        [string]$DestDir
    )
    $Files = Get-ChildItem -LiteralPath $SrcDir -File -Force
    foreach ($f in $Files) {
        Copy-FileUtf8NoBom -SrcFile $f.FullName -DestFile (Join-Path $DestDir $f.Name)
    }
}

$AllTargets = @("antigravity", "gemini-cli", "claude", "codex", "cursor", "windsurf", "devin", "copilot")
$Requested = @($Target.Split(",") | ForEach-Object { $_.Trim().ToLowerInvariant() } | Where-Object { $_ -ne "" })
if ($Requested.Count -eq 0) {
    throw "No valid targets specified for --target '$Target'. Allowed: $($AllTargets -join ', '), all"
}
if ($Requested -contains "all") {
    $ResolvedTargets = $AllTargets
} else {
    $Seen = @{}
    $ResolvedTargets = @()
    foreach ($t in $Requested) {
        if ($AllTargets -notcontains $t) {
            throw "Unknown target '$t'. Allowed: $($AllTargets -join ', '), all"
        }
        if (-not $Seen.ContainsKey($t)) {
            $Seen[$t] = $true
            $ResolvedTargets += $t
        }
    }
}

$SkillsSrc = Join-Path $RepoRoot "skills"

foreach ($t in $ResolvedTargets) {
    Write-Host "=== Installing target '$t' (scope: $Scope) ==="
    switch ($t) {
        "antigravity" {
            if ($Scope -eq "global") {
                $cfgDir = Join-Path $HomeDir ".gemini\config"
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "GEMINI.md") -DestFile (Join-Path $cfgDir "GEMINI.md")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $cfgDir "skills")
            } else {
                Copy-RuleDirectoryFiles -SrcDir (Join-Path $RepoRoot ".agents\rules") -DestDir (Join-Path $ProjectDir ".agents\rules")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $ProjectDir ".agents\skills")
            }
        }
        "gemini-cli" {
            if ($Scope -eq "global") {
                $gemDir = Join-Path $HomeDir ".gemini"
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "adapters\gemini-cli\GEMINI.md") -DestFile (Join-Path $gemDir "GEMINI.md")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $gemDir "skills")
            } else {
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "GEMINI.md") -DestFile (Join-Path $ProjectDir "GEMINI.md")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $ProjectDir ".gemini\skills")
            }
        }
        "claude" {
            if ($Scope -eq "global") {
                $clDir = Join-Path $HomeDir ".claude"
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "CLAUDE.md") -DestFile (Join-Path $clDir "CLAUDE.md")
                Copy-RuleDirectoryFiles -SrcDir (Join-Path $RepoRoot ".claude\rules") -DestDir (Join-Path $clDir "rules")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $clDir "skills")
            } else {
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "CLAUDE.md") -DestFile (Join-Path $ProjectDir "CLAUDE.md")
                Copy-RuleDirectoryFiles -SrcDir (Join-Path $RepoRoot ".claude\rules") -DestDir (Join-Path $ProjectDir ".claude\rules")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $ProjectDir ".claude\skills")
            }
        }
        "codex" {
            if ($Scope -eq "global") {
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "AGENTS.md") -DestFile (Join-Path $HomeDir ".codex\AGENTS.md")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $HomeDir ".agents\skills")
            } else {
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "AGENTS.md") -DestFile (Join-Path $ProjectDir "AGENTS.md")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $ProjectDir ".agents\skills")
            }
        }
        "cursor" {
            if ($Scope -eq "global") {
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $HomeDir ".cursor\skills")
                Write-Host "[NOTE] Cursor global User Rules live in Cursor Settings -> Rules -> User Rules. Paste from adapters\windsurf\global_rules.md or AGENTS.md."
            } else {
                Copy-RuleDirectoryFiles -SrcDir (Join-Path $RepoRoot ".cursor\rules") -DestDir (Join-Path $ProjectDir ".cursor\rules")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $ProjectDir ".cursor\skills")
            }
        }
        "windsurf" {
            if ($Scope -eq "global") {
                $wsMem = Join-Path $HomeDir ".codeium\windsurf\memories\global_rules.md"
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "adapters\windsurf\global_rules.md") -DestFile $wsMem
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $HomeDir ".codeium\windsurf\skills")
            } else {
                Copy-RuleDirectoryFiles -SrcDir (Join-Path $RepoRoot ".windsurf\rules") -DestDir (Join-Path $ProjectDir ".windsurf\rules")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $ProjectDir ".windsurf\skills")
            }
        }
        "devin" {
            if ($Scope -eq "global") {
                Copy-RuleDirectoryFiles -SrcDir (Join-Path $RepoRoot "adapters\devin\rules") -DestDir (Join-Path $HomeDir ".devin\rules")
            } else {
                Copy-RuleDirectoryFiles -SrcDir (Join-Path $RepoRoot "adapters\devin\rules") -DestDir (Join-Path $ProjectDir ".devin\rules")
            }
        }
        "copilot" {
            if ($Scope -eq "global") {
                $copDir = Join-Path $HomeDir ".copilot"
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot "adapters\copilot\copilot-instructions.md") -DestFile (Join-Path $copDir "copilot-instructions.md")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $copDir "skills")
                Write-Host "[NOTE] For VS Code user-level Copilot instructions, copy .github\instructions\*.instructions.md into `$env:APPDATA\Code\User\prompts\"
            } else {
                Copy-FileUtf8NoBom -SrcFile (Join-Path $RepoRoot ".github\copilot-instructions.md") -DestFile (Join-Path $ProjectDir ".github\copilot-instructions.md")
                Copy-RuleDirectoryFiles -SrcDir (Join-Path $RepoRoot ".github\instructions") -DestDir (Join-Path $ProjectDir ".github\instructions")
                Copy-DirectoryClean -SrcDir $SkillsSrc -DestDir (Join-Path $ProjectDir ".github\skills")
            }
        }
    }
}

Write-Host "Omnia installation complete."
