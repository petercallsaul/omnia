#!/usr/bin/env bash
set -euo pipefail

TARGET="antigravity"
SCOPE="global"
PROJECT_DIR="$(pwd)"
HOME_DIR="${HOME}"
DRY_RUN=0

usage() {
  cat <<'EOF'
Omnia Installer (POSIX / Bash)

Usage:
  ./install.sh [--target <targets>] [--scope <global|project>] [--project-dir <path>] [--home-dir <path>] [--dry-run] [--help]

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
  --project-dir Target workspace directory when --scope project (default: pwd)
  --home-dir    Override HOME directory (useful for isolated testing)
  --dry-run     Print planned actions without writing files
  --help        Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --dry-run)
      DRY_RUN=1
      shift
      ;;
    --target)
      [[ $# -ge 2 ]] || { echo "Missing value for --target" >&2; exit 2; }
      TARGET="$2"
      shift 2
      ;;
    --scope)
      [[ $# -ge 2 ]] || { echo "Missing value for --scope" >&2; exit 2; }
      SCOPE="$(printf '%s' "$2" | tr '[:upper:]' '[:lower:]')"
      shift 2
      ;;
    --project-dir)
      [[ $# -ge 2 ]] || { echo "Missing value for --project-dir" >&2; exit 2; }
      PROJECT_DIR="$2"
      shift 2
      ;;
    --home-dir)
      [[ $# -ge 2 ]] || { echo "Missing value for --home-dir" >&2; exit 2; }
      HOME_DIR="$2"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1 (use --help for usage)" >&2
      exit 2
      ;;
  esac
done

if [[ "$SCOPE" != "global" && "$SCOPE" != "project" ]]; then
  echo "Invalid --scope '$SCOPE'. Expected 'global' or 'project'." >&2
  exit 2
fi

normalize_dir() {
  local p="$1"
  if [[ "$p" != "/" ]]; then
    p="${p%/}"
  fi
  printf '%s' "$p"
}

HOME_DIR="$(normalize_dir "$HOME_DIR")"
PROJECT_DIR="$(normalize_dir "$PROJECT_DIR")"

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TIMESTAMP="$(date +%Y%m%d%H%M%S)"
if [[ "$SCOPE" == "global" ]]; then
  BASE_ROOT="$HOME_DIR"
else
  BASE_ROOT="$PROJECT_DIR"
fi
BACKUP_BASE="${BASE_ROOT}/.omnia-backups"
BACKUP_ROOT="${BACKUP_BASE}/${TIMESTAMP}-$$"
if [[ -e "$BACKUP_ROOT" ]]; then
  _bsuf=1
  while [[ -e "${BACKUP_ROOT}-${_bsuf}" ]]; do
    _bsuf=$((_bsuf + 1))
  done
  BACKUP_ROOT="${BACKUP_ROOT}-${_bsuf}"
fi

same_resolved_path() {
  local a="$1"
  local b="$2"
  local ra rb
  if [[ -e "$a" && -e "$b" ]]; then
    if [[ -d "$a" && -d "$b" ]]; then
      ra="$(cd "$a" && pwd -P)"
      rb="$(cd "$b" && pwd -P)"
      [[ "$ra" == "$rb" ]] && return 0
    elif [[ -f "$a" && -f "$b" ]]; then
      ra="$(cd "$(dirname "$a")" && pwd -P)/$(basename "$a")"
      rb="$(cd "$(dirname "$b")" && pwd -P)/$(basename "$b")"
      [[ "$ra" == "$rb" ]] && return 0
    fi
  fi
  return 1
}

if [[ "$SCOPE" == "project" ]] && same_resolved_path "$PROJECT_DIR" "$REPO_ROOT"; then
  echo "Refusing --scope project targeting the Omnia source repository itself ($REPO_ROOT). Pass a target workspace via --project-dir." >&2
  exit 2
fi

backup_if_exists() {
  local dest="$1"
  if [[ -e "$dest" ]]; then
    local rel="${dest#"${BASE_ROOT}/"}"
    if [[ "$rel" == "$dest" ]]; then
      rel="$(basename "$dest")"
    fi
    local bdest="${BACKUP_ROOT}/${rel}"
    if [[ "$DRY_RUN" -eq 1 ]]; then
      echo "[DRY-RUN] Backup $dest -> $bdest"
      return
    fi
    if [[ -e "$bdest" ]]; then
      return
    fi
    mkdir -p "$(dirname "$bdest")"
    cp -R "$dest" "$bdest"
  fi
}

copy_file_clean() {
  local src="$1"
  local dest="$2"
  [[ -f "$src" ]] || { echo "Source file missing: $src" >&2; exit 1; }
  if same_resolved_path "$src" "$dest"; then
    echo "[SKIP] Source and destination are identical: $dest"
    return
  fi
  backup_if_exists "$dest"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[DRY-RUN] Copy $src -> $dest"
    return
  fi
  mkdir -p "$(dirname "$dest")"
  cp "$src" "$dest"
  echo "[OK] $dest"
}

copy_skills_dir() {
  local src="$1"
  local dest="$2"
  [[ -d "$src" ]] || { echo "Skills dir missing: $src" >&2; exit 1; }
  if same_resolved_path "$src" "$dest"; then
    echo "[SKIP] Source and destination skills directory are identical: $dest"
    return
  fi
  backup_if_exists "$dest"
  if [[ "$DRY_RUN" -eq 1 ]]; then
    echo "[DRY-RUN] Sync $src -> $dest"
    return
  fi
  mkdir -p "$dest"
  # Clean-replace each bundled skill subdirectory so stale obsolete files are removed
  # while preserving any unrelated user-installed custom skills in $dest.
  local sdir sname
  for sdir in "${src}"/*; do
    [[ -d "$sdir" ]] || continue
    sname="$(basename "$sdir")"
    if [[ -e "${dest}/${sname}" ]]; then
      rm -rf "${dest:?}/${sname}"
    fi
  done
  if command -v rsync >/dev/null 2>&1; then
    rsync -a --exclude='__pycache__' --exclude='*.pyc' "${src}/" "${dest}/"
  else
    cp -R "${src}/." "${dest}/"
    find "$dest" -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
    find "$dest" -type f -name "*.pyc" -delete 2>/dev/null || true
  fi
  echo "[OK] Synced skills to $dest"
}

copy_rule_files() {
  local src_dir="$1"
  local dest_dir="$2"
  for f in "${src_dir}"/*; do
    [[ -f "$f" ]] || continue
    copy_file_clean "$f" "${dest_dir}/$(basename "$f")"
  done
}

trim_ws() {
  local s="$1"
  s="${s#"${s%%[![:space:]]*}"}"
  s="${s%"${s##*[![:space:]]}"}"
  printf '%s' "$s"
}

ALL_TARGETS=(antigravity gemini-cli claude codex cursor windsurf devin copilot)
RESOLVED=()
IFS=',' read -r -a RAW_TARGETS <<< "$TARGET"
for raw_t in "${RAW_TARGETS[@]}"; do
  t="$(printf '%s' "$raw_t" | tr '[:upper:]' '[:lower:]')"
  t="$(trim_ws "$t")"
  [[ -n "$t" ]] || continue
  if [[ "$t" == "all" ]]; then
    RESOLVED=("${ALL_TARGETS[@]}")
    break
  fi
  valid=0
  for a in "${ALL_TARGETS[@]}"; do
    if [[ "$a" == "$t" ]]; then valid=1; break; fi
  done
  if [[ "$valid" -ne 1 ]]; then
    echo "Unknown target '$t'. Allowed: ${ALL_TARGETS[*]}, all" >&2
    exit 2
  fi
  dup=0
  if [[ ${#RESOLVED[@]} -gt 0 ]]; then
    for r in "${RESOLVED[@]}"; do
      if [[ "$r" == "$t" ]]; then dup=1; break; fi
    done
  fi
  if [[ "$dup" -eq 0 ]]; then
    RESOLVED+=("$t")
  fi
done

if [[ ${#RESOLVED[@]} -eq 0 ]]; then
  echo "No valid targets specified for --target '$TARGET'. Allowed: ${ALL_TARGETS[*]}, all" >&2
  exit 2
fi

SKILLS_SRC="${REPO_ROOT}/skills"

for t in "${RESOLVED[@]}"; do
  echo "=== Installing target '${t}' (scope: ${SCOPE}) ==="
  case "$t" in
    antigravity)
      if [[ "$SCOPE" == "global" ]]; then
        copy_file_clean "${REPO_ROOT}/GEMINI.md" "${HOME_DIR}/.gemini/config/GEMINI.md"
        copy_skills_dir "$SKILLS_SRC" "${HOME_DIR}/.gemini/config/skills"
      else
        copy_rule_files "${REPO_ROOT}/.agents/rules" "${PROJECT_DIR}/.agents/rules"
        copy_skills_dir "$SKILLS_SRC" "${PROJECT_DIR}/.agents/skills"
      fi
      ;;
    gemini-cli)
      if [[ "$SCOPE" == "global" ]]; then
        copy_file_clean "${REPO_ROOT}/adapters/gemini-cli/GEMINI.md" "${HOME_DIR}/.gemini/GEMINI.md"
        copy_skills_dir "$SKILLS_SRC" "${HOME_DIR}/.gemini/skills"
      else
        copy_file_clean "${REPO_ROOT}/GEMINI.md" "${PROJECT_DIR}/GEMINI.md"
        copy_skills_dir "$SKILLS_SRC" "${PROJECT_DIR}/.gemini/skills"
      fi
      ;;
    claude)
      if [[ "$SCOPE" == "global" ]]; then
        copy_file_clean "${REPO_ROOT}/CLAUDE.md" "${HOME_DIR}/.claude/CLAUDE.md"
        copy_rule_files "${REPO_ROOT}/.claude/rules" "${HOME_DIR}/.claude/rules"
        copy_skills_dir "$SKILLS_SRC" "${HOME_DIR}/.claude/skills"
      else
        copy_file_clean "${REPO_ROOT}/CLAUDE.md" "${PROJECT_DIR}/CLAUDE.md"
        copy_rule_files "${REPO_ROOT}/.claude/rules" "${PROJECT_DIR}/.claude/rules"
        copy_skills_dir "$SKILLS_SRC" "${PROJECT_DIR}/.claude/skills"
      fi
      ;;
    codex)
      if [[ "$SCOPE" == "global" ]]; then
        copy_file_clean "${REPO_ROOT}/AGENTS.md" "${HOME_DIR}/.codex/AGENTS.md"
        copy_skills_dir "$SKILLS_SRC" "${HOME_DIR}/.agents/skills"
      else
        copy_file_clean "${REPO_ROOT}/AGENTS.md" "${PROJECT_DIR}/AGENTS.md"
        copy_skills_dir "$SKILLS_SRC" "${PROJECT_DIR}/.agents/skills"
      fi
      ;;
    cursor)
      if [[ "$SCOPE" == "global" ]]; then
        copy_skills_dir "$SKILLS_SRC" "${HOME_DIR}/.cursor/skills"
        echo "[NOTE] Paste adapters/windsurf/global_rules.md or AGENTS.md into Cursor Settings -> Rules -> User Rules."
      else
        copy_rule_files "${REPO_ROOT}/.cursor/rules" "${PROJECT_DIR}/.cursor/rules"
        copy_skills_dir "$SKILLS_SRC" "${PROJECT_DIR}/.cursor/skills"
      fi
      ;;
    windsurf)
      if [[ "$SCOPE" == "global" ]]; then
        copy_file_clean "${REPO_ROOT}/adapters/windsurf/global_rules.md" "${HOME_DIR}/.codeium/windsurf/memories/global_rules.md"
        copy_skills_dir "$SKILLS_SRC" "${HOME_DIR}/.codeium/windsurf/skills"
      else
        copy_rule_files "${REPO_ROOT}/.windsurf/rules" "${PROJECT_DIR}/.windsurf/rules"
        copy_skills_dir "$SKILLS_SRC" "${PROJECT_DIR}/.windsurf/skills"
      fi
      ;;
    devin)
      if [[ "$SCOPE" == "global" ]]; then
        copy_rule_files "${REPO_ROOT}/adapters/devin/rules" "${HOME_DIR}/.devin/rules"
      else
        copy_rule_files "${REPO_ROOT}/adapters/devin/rules" "${PROJECT_DIR}/.devin/rules"
      fi
      ;;
    copilot)
      if [[ "$SCOPE" == "global" ]]; then
        copy_file_clean "${REPO_ROOT}/adapters/copilot/copilot-instructions.md" "${HOME_DIR}/.copilot/copilot-instructions.md"
        copy_skills_dir "$SKILLS_SRC" "${HOME_DIR}/.copilot/skills"
        echo "[NOTE] For VS Code user-level Copilot instructions, copy .github/instructions/*.instructions.md to VS Code User/prompts/ (Linux: ~/.config/Code/User/prompts/, macOS: ~/Library/Application Support/Code/User/prompts/)."
      else
        copy_file_clean "${REPO_ROOT}/.github/copilot-instructions.md" "${PROJECT_DIR}/.github/copilot-instructions.md"
        copy_rule_files "${REPO_ROOT}/.github/instructions" "${PROJECT_DIR}/.github/instructions"
        copy_skills_dir "$SKILLS_SRC" "${PROJECT_DIR}/.github/skills"
      fi
      ;;
  esac
done

echo "Omnia installation complete."
