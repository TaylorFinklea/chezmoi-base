#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "$0")/.." && pwd)
home_pattern='/(Users|home)/''[^/[:space:]]+'

fail() {
  printf 'test-herdr-hooks: %s\n' "$1" >&2
  exit 1
}

check_hook() {
  local id=$1 hook="$repo_root/$2"
  [[ -s "$hook" && -x "$hook" ]] || fail "$id hook missing, empty or not executable"
  case "$(head -n 1 "$hook")" in
    '#!/bin/sh'|'#!/usr/bin/env sh') sh -n "$hook" ;;
    '#!/bin/bash'|'#!/usr/bin/env bash') bash -n "$hook" ;;
    *) fail "$id hook has an unexpected shebang" ;;
  esac
  if grep -Eq "$home_pattern" "$hook"; then
    fail "$id hook contains a private home path"
  fi
  if grep -iq moshi "$hook"; then
    fail "$id hook mentions moshi"
  fi
  grep -Fxq "# HERDR_INTEGRATION_ID=$id" "$hook" || fail "$id hook missing matching integration ID"
}

check_hook claude dot_claude/hooks/executable_herdr-agent-state.sh
check_hook codex dot_codex/executable_herdr-agent-state.sh
printf 'test-herdr-hooks: all assertions passed\n'
