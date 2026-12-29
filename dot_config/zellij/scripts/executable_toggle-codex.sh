#!/bin/sh
set -eu
export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"

name="Codex (popup)"
panes=$(zellij action list-panes --json)
state=$(printf '%s\n' "$panes" | jq -er --arg origin "$ZELLIJ_ORIGIN_PANE_ID" --arg name "$name" '
    def pane_id: (if .is_plugin then "plugin_" else "terminal_" end) + (.id | tostring);
    first(.[] | select(pane_id == $origin) | .tab_id) as $tab |
    (first(.[] | select(.tab_id == $tab and .is_floating and (.is_plugin | not) and .title == $name)) // null) as $popup |
    [$tab, (if $popup then ($popup | pane_id) else "absent" end), $popup.is_focused] | @tsv
')
read -r tab pane focused <<EOF
$state
EOF

if [ "$pane" = absent ]; then
    exec zellij action new-pane --tab-id "$tab" --floating --name "$name" --cwd "$PWD" \
        --x 3% --y 23% --width 94% --height 74% --close-on-exit -- codex
fi

# A hidden floating pane can still be marked focused.
if [ "$focused" = true ]; then
    if zellij action are-floating-panes-visible --tab-id "$tab"; then
        exec zellij action hide-floating-panes --tab-id "$tab"
    else
        status=$?
        [ "$status" -eq 2 ] || exit "$status"
    fi
fi
exec zellij action focus-pane-id "$pane"
