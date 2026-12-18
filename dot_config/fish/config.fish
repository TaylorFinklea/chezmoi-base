# The following lines were added by Docker Desktop to add commands to your PATH.
export PATH="$PATH:$HOME/.docker/bin"
# End of Docker Desktop section.

# Fish Shell Configuration
# ~/.config/fish/config.fish

# ============================================================================
# PATH
# ============================================================================

fish_add_path /opt/homebrew/bin
fish_add_path ~/.local/bin
fish_add_path ~/.config/emacs/bin
fish_add_path ~/.cargo/bin
fish_add_path ~/go/bin
fish_add_path --append ~/.local/share/nvim/mason/bin

# ============================================================================
# VI MODE & KEY BINDINGS
# ============================================================================

# Enable vi key bindings
fish_vi_key_bindings

# Custom key bindings
function fish_user_key_bindings
    for mode in insert default visual
        bind -M $mode \cf forward-char
        bind -M $mode \ef forward-word
    end
end

# Cursor shape configuration
set fish_vi_force_cursor 1
set fish_cursor_default block
set fish_cursor_insert line
set fish_cursor_replace_one underscore
set fish_cursor_replace underscore
set fish_cursor_external line
set fish_cursor_visual block

# ============================================================================
# THEME
# ============================================================================

# Pure prompt colors (if using pure theme)
set --universal pure_color_primary 18CAE6
set --universal pure_color_success A220EA

# Theme date format
set -g theme_date_format "+ %H:%M"

# ============================================================================
# ALIASES
# ============================================================================

# Git shortcuts
alias ga="git add ."
alias gc="git commit"
alias gpu="git push"
alias gpl="git pull"
alias gs="git status"
alias gd="git diff"
alias gl="git log --oneline --graph --decorate"

# Utilities
alias mvall="find . -mindepth 2 -type f -exec mv -i '{}' . ';'"
# Modern replacements
alias y="yazi"

# List variations
alias ll="ls -l"
alias la="ls -lah"

# Modern CLI tools (if installed)
if command -v eza > /dev/null
    alias ls="eza --icons"
    alias ll="eza --icons -l"
    alias la="eza --icons -la"
end

if command -v bat > /dev/null
    alias cat="bat"
end

if command -v btm > /dev/null
    alias top="btm"
end

# Safety nets
alias rm="rm -i"
alias mv="mv -i"
alias cp="cp -i"

# Chezmoi shortcuts
alias cz="chezmoi"
alias cup="chezmoi-sync"          # Pull, classify drift, and safely converge
alias czd="chezmoi diff"          # See what would change
alias cze="chezmoi edit"          # Edit a managed file
alias czs="chezmoi status"        # Check status

# AI harness shortcuts
alias cx="codex"

# ============================================================================
# FUNCTIONS
# ============================================================================

# Quick directory creation and navigation
function mkcd
    mkdir -p $argv[1]
    cd $argv[1]
end

# Extract various archive types
function extract
    if test -f $argv[1]
        switch $argv[1]
            case '*.tar.bz2'
                tar xjf $argv[1]
            case '*.tar.gz'
                tar xzf $argv[1]
            case '*.bz2'
                bunzip2 $argv[1]
            case '*.gz'
                gunzip $argv[1]
            case '*.tar'
                tar xf $argv[1]
            case '*.tbz2'
                tar xjf $argv[1]
            case '*.tgz'
                tar xzf $argv[1]
            case '*.zip'
                unzip $argv[1]
            case '*.Z'
                uncompress $argv[1]
            case '*.7z'
                7z x $argv[1]
            case '*'
                echo "'$argv[1]' cannot be extracted"
        end
    else
        echo "'$argv[1]' is not a valid file"
    end
end

# Quick find
function f
    find . -name "*$argv[1]*"
end

# ============================================================================
# TOOL INITIALIZATION
# ============================================================================

# Starship prompt
if command -v starship > /dev/null
    starship init fish | source
end

# Zoxide (smart cd)
if command -v zoxide > /dev/null
    zoxide init fish | source
end

# Atuin (shell history)
if command -v atuin > /dev/null
    atuin init fish | source
end

# Browse fish history above the prompt. Atuin remains on Ctrl-R.
if status is-interactive
    if not functions -q __history_picker_original_prompt
        functions -c fish_prompt __history_picker_original_prompt
    end

    function __history_picker_clear
        set -e -g __history_picker_active
        set -e -g __history_picker_first
        set -e -g __history_picker_exhausted
        set -e -g __history_picker_items
        set -e -g __history_picker_selected
        set -e -g __history_picker_selected_index
        set -e -g __history_picker_original
        set -e -g __history_picker_cursor
    end

    # A paste or other edit that skipped the picker's bindings ends the picker.
    function __history_picker_drop_stale
        set -q __history_picker_active; or return 1
        # commandline -b ends with a newline; keep the buffer's own newlines.
        set -l buffer (commandline -b | string collect -N)
        test "$buffer" = "$__history_picker_selected"\n; and return 1
        __history_picker_clear
        if test "$fish_bind_mode" = history_picker
            set fish_bind_mode insert
        end
        return 0
    end

    function __history_picker_draw
        if not set -q __history_picker_active
            return
        end

        if __history_picker_drop_stale
            return
        end

        set -l count (count $__history_picker_items)
        if test "$count" -eq 0
            __history_picker_clear
            return
        end

        set_color --bold 2FD6E0
        printf '  HISTORY'
        if functions -q _atuin_search; and test "$COLUMNS" -ge 26
            set_color normal
            set_color B8BCD8
            printf '   Ctrl+R → Atuin'
        end
        printf '\n'
        set_color normal

        # History search returns newest first. Draw oldest first so the
        # newest candidate sits nearest the editor.
        set -l rows (math "max(1, min(15, $LINES - 5))")
        set -l selected $__history_picker_selected_index
        # Keep the window still until the selection crosses either edge.
        set -l first (math "min($__history_picker_first, $selected, $count - $rows + 1)")
        set -g __history_picker_first (math "max(1, $first, $selected - $rows + 1)")
        set -l last (math "min($count, $__history_picker_first + $rows - 1)")
        for index in (seq $last -1 $__history_picker_first)
            set -l entry "$__history_picker_items[$index]"
            set -l display (string escape --style=script -- "$entry")
            set -l width (math "max(12, $COLUMNS - 12)")
            set display (string shorten --max $width -- "$display")

            if test "$index" -eq "$__history_picker_selected_index"
                set_color --background 2C2C4A
                set_color 63E6EE
                printf '  › '
                set_color D8DCF0
                printf '%s' "$display"
                set_color normal
            else
                set_color B8BCD8
                printf '    %s' "$display"
                set_color normal
            end
            printf '\n'
        end
    end

    function fish_prompt
        # Render the original prompt first, while $status and $pipestatus
        # still describe the last command.
        set -l prompt_output (__history_picker_original_prompt $argv | string collect -N)
        __history_picker_draw
        printf '%s' $prompt_output
    end

    function __history_picker_choose --argument-names index
        set -g __history_picker_selected_index $index
        set -g __history_picker_selected "$__history_picker_items[$index]"
        commandline -r -- "$__history_picker_selected"
        commandline -C (string length -- "$__history_picker_selected")
        set fish_bind_mode history_picker
        commandline -f force-repaint
    end

    # Grow the result set only when scrolling past the loaded matches.
    function __history_picker_load --argument-names prefix limit
        set -l args
        if test -n "$prefix"
            set args --prefix -- "$prefix"
        end
        set -g __history_picker_items (builtin history search --null --max $limit $args | string split0)
        if test (count $__history_picker_items) -lt $limit
            set -g __history_picker_exhausted 1
        end
    end

    function __history_picker_up
        if __history_picker_drop_stale
            commandline -f force-repaint
        end
        if set -q __history_picker_active
            set -l next (math $__history_picker_selected_index + 1)
            if test "$next" -gt (count $__history_picker_items); and not set -q __history_picker_exhausted
                __history_picker_load "$__history_picker_original" (math "2 * ($next - 1)")
            end
            if test "$next" -le (count $__history_picker_items)
                __history_picker_choose $next
            end
            return
        end

        if commandline --paging-mode; or commandline --search-mode
            up-or-search
            return
        end

        set -l original (commandline -b | string collect)
        if string match -q -r '\n' -- "$original"; or test (commandline -L) -gt 1
            up-or-search
            return
        end

        __history_picker_load "$original" 32
        if test (count $__history_picker_items) -eq 0
            up-or-search
            return
        end

        set -g __history_picker_first 1
        set -g __history_picker_original "$original"
        set -g __history_picker_cursor (commandline -C)
        set -g __history_picker_active 1
        __history_picker_choose 1
    end

    function __history_picker_down
        if __history_picker_drop_stale
            commandline -f force-repaint
        end
        if set -q __history_picker_active
            if test "$__history_picker_selected_index" -eq 1
                set -l original "$__history_picker_original"
                set -l cursor $__history_picker_cursor
                commandline -r -- "$original"
                commandline -C $cursor
                __history_picker_clear
                set fish_bind_mode insert
                commandline -f force-repaint
                return
            end

            __history_picker_choose (math $__history_picker_selected_index - 1)
            return
        end

        if commandline --paging-mode; or commandline --search-mode
            down-or-search
            return
        end

        down-or-search
    end

    function __history_picker_escape
        if __history_picker_drop_stale
            commandline -f force-repaint
        end
        if set -q __history_picker_active
            set -l original "$__history_picker_original"
            set -l cursor $__history_picker_cursor
            commandline -r -- "$original"
            commandline -C $cursor
            __history_picker_clear
        end

        # Preserve fish's vi-mode Escape behavior.
        if commandline --paging-mode
            commandline -f cancel
        else
            set fish_bind_mode default
            if test (count (commandline --cut-at-cursor | tail -c2)) != 2
                commandline -f backward-char
            end
            commandline -f repaint-mode
        end
        commandline -f force-repaint
    end

    function __history_picker_enter
        if set -q __history_picker_active
            __history_picker_clear
            set fish_bind_mode insert
            commandline -f force-repaint
        else
            commandline -f execute
        end
    end

    function __history_picker_leave_for_edit
        __history_picker_clear
        set fish_bind_mode insert
        commandline -f force-repaint
    end

    function __history_picker_cancel_line
        __history_picker_clear
        set fish_bind_mode insert
        commandline -f clear-commandline
        commandline -f force-repaint
    end

    function __history_picker_atuin
        __history_picker_clear
        set fish_bind_mode insert
        commandline -f force-repaint
        if functions -q _atuin_search
            _atuin_search
        end
    end

    bind -M insert up __history_picker_up

    bind -M history_picker up __history_picker_up
    bind -M history_picker down __history_picker_down
    bind -M history_picker enter __history_picker_enter
    bind -M history_picker escape __history_picker_escape
    bind -M history_picker ctrl-c __history_picker_cancel_line
    bind -M history_picker ctrl-r __history_picker_atuin
    bind -M history_picker tab 'set fish_bind_mode insert; __history_picker_clear; commandline -f force-repaint; commandline -f complete'
    bind -M history_picker ctrl-i 'set fish_bind_mode insert; __history_picker_clear; commandline -f force-repaint; commandline -f complete'

    bind -M history_picker left backward-char
    bind -M history_picker right forward-char
    bind -M history_picker ctrl-left backward-token
    bind -M history_picker ctrl-right forward-token
    bind -M history_picker home beginning-of-line
    bind -M history_picker end end-of-line

    bind -M history_picker '' self-insert __history_picker_leave_for_edit
    bind -M history_picker space self-insert expand-abbr __history_picker_leave_for_edit
    bind -M history_picker \; self-insert expand-abbr __history_picker_leave_for_edit
    bind -M history_picker \| self-insert expand-abbr __history_picker_leave_for_edit
    bind -M history_picker \& self-insert expand-abbr __history_picker_leave_for_edit
    bind -M history_picker \> self-insert expand-abbr __history_picker_leave_for_edit
    bind -M history_picker \< self-insert expand-abbr __history_picker_leave_for_edit
    bind -M history_picker \) self-insert expand-abbr __history_picker_leave_for_edit

    bind -M history_picker backspace backward-delete-char __history_picker_leave_for_edit
    bind -M history_picker delete delete-char __history_picker_leave_for_edit
    bind -M history_picker ctrl-h backward-delete-char __history_picker_leave_for_edit
    bind -M history_picker ctrl-d delete-or-exit __history_picker_leave_for_edit
    bind -M history_picker ctrl-u backward-kill-line __history_picker_leave_for_edit
    bind -M history_picker ctrl-k kill-line __history_picker_leave_for_edit
    bind -M history_picker ctrl-w backward-kill-path-component __history_picker_leave_for_edit
    bind -M history_picker alt-d kill-word __history_picker_leave_for_edit
    bind -M history_picker alt-backspace backward-kill-word __history_picker_leave_for_edit
    bind -M history_picker ctrl-v fish_clipboard_paste __history_picker_leave_for_edit
    bind -M history_picker ctrl-y yank __history_picker_leave_for_edit
    bind -M history_picker alt-y yank-pop __history_picker_leave_for_edit
end

# ============================================================================
# ENVIRONMENT-SPECIFIC SETTINGS
# ============================================================================

# Load local customizations if they exist
if test -f ~/.config/fish/config.local.fish
    source ~/.config/fish/config.local.fish
end

set -gx LANG en_US.UTF-8
set -gx LC_ALL en_US.UTF-8
set -gx EDITOR nvim
set -gx VISUAL nvim
