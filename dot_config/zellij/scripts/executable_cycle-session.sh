#!/bin/sh
set -eu
export PATH="/opt/homebrew/bin:$HOME/.local/bin:$PATH"

case "$1" in
    next|previous) ;;
    *) exit 2 ;;
esac

# The short listing omits the EXITED marker.
sessions=$(zellij list-sessions --no-formatting)
target=$(printf '%s\n' "$sessions" |
    sed -En 's/ \[Created [^]]* ago\] *(\(current\))?$//p' |
    LC_ALL=C sort |
    awk -v direction="$1" '
        { names[NR] = $0 }
        ($0 "") == ENVIRON["ZELLIJ_SESSION_NAME"] { current = NR }
        END {
            if (current && NR > 1)
                print names[direction == "next" ? current % NR + 1 : (current + NR - 2) % NR + 1]
        }')
[ -n "$target" ] || exit 0
exec zellij action switch-session -- "$target"
