#!/bin/sh
export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"

unset GH_REPO
repo=$(GH_PROMPT_DISABLED=1 gh repo view --json nameWithOwner -q .nameWithOwner)
if [ -n "$repo" ]; then
    config="$HOME/.config/gh-dash/herdr.yml"
    [ -f "$config" ] && set -- --config "$config"
    GH_REPO="$repo" gh dash "$@" && exit 0
    echo "gh dash failed. Press Enter to close."
else
    echo "Cannot open PRs here. Press Enter to close."
fi
read -r reply
