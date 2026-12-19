-- Rex configuration, managed by chezmoi as ~/.config/rex/init.lua.
-- Rex reads this file on the server; it does not watch for changes.
-- Validate a change: `rex config check`   Apply a change: `rex config reload`

-- Keep the ctrl+a prefix used by the tmux config in this repository, so the
-- same muscle memory works in both multiplexers. Prefix sequences consume the
-- prefix key, so bind ctrl+a>ctrl+a to still reach programs that need it.
local prefix = "ctrl+a"

------------------------------------------------------------------ windows ---
rex.bind(prefix .. ">c", "client.tab.new")
rex.bind(prefix .. ">n", "client.tab.next")
-- Cmd+j/k, in the same direction as the Cmd+Shift+j/k session keys. The Rex
-- app sends Cmd keys directly; the alt+ forms cover the same keys when Rex
-- runs in a terminal through Ghostty.
rex.bind("cmd+j", "client.tab.next")
rex.bind("cmd+k", "client.tab.previous")
rex.bind("alt+j", "client.tab.next")
rex.bind("alt+k", "client.tab.previous")
rex.bind(prefix .. ">,", "client.tab.rename")
rex.bind(prefix .. ">shift+x", "client.tab.close")

for index = 1, 9 do
  rex.bind(prefix .. ">" .. index, "client.tab.goto", { index = index })
end

------------------------------------------------------------------- panes ---
-- % and " on a US layout, matching tmux; v and - match Herdr.
rex.bind(prefix .. ">shift+5", "pane.split", { direction = "right" })
rex.bind(prefix .. ">shift+'", "pane.split", { direction = "down" })
rex.bind(prefix .. ">v", "pane.split", { direction = "right" })
rex.bind(prefix .. ">-", "pane.split", { direction = "down" })
rex.bind(prefix .. ">z", "pane.zoom")
rex.bind(prefix .. ">[", "pane.copy_mode.enter")
rex.bind(prefix .. ">x", "pane.close")
rex.bind(prefix .. ">space", "pane.balance")

-- Vim-style pane focus.
rex.bind(prefix .. ">h", "pane.focus.left")
rex.bind(prefix .. ">j", "pane.focus.down")
rex.bind(prefix .. ">k", "pane.focus.up")
rex.bind(prefix .. ">l", "pane.focus.right")
-- Cycle panes in the tab, matching Herdr. The Rex app's Cmd+[ and Cmd+] do
-- this by default; here they go back and forward through history instead.
rex.bind(prefix .. ">tab", "pane.focus_next")
rex.bind(prefix .. ">shift+tab", "pane.focus_previous")

----------------------------------------------------------------- history ---
-- Back to the pane you were in before, in any tab or session, and forward
-- again. The Rex app's defaults for these are Alt+Cmd+[ and Alt+Cmd+].
rex.bind("cmd+[", "client.navigate.back")
rex.bind("cmd+]", "client.navigate.forward")

----------------------------------------------------------------- sessions ---
rex.bind(prefix .. ">s", "session.switch")
-- The Rex app's default for this is Cmd+K, which goes to the previous tab here.
rex.bind("cmd+s", "session.switch")
-- Programs by status (blocked, failed, done, working), to jump to the one
-- that needs attention. The Rex app ships no key for it.
rex.bind("cmd+u", "pane.view_activity")
-- Cmd+Shift+j/k; the alt+shift+ forms cover the same keys through Ghostty.
rex.bind("cmd+shift+j", "session.next")
rex.bind("cmd+shift+k", "session.previous")
rex.bind("alt+shift+j", "session.next")
rex.bind("alt+shift+k", "session.previous")
rex.bind(prefix .. ">shift+n", "session.new")
rex.bind(prefix .. ">shift+r", "session.rename")

------------------------------------------------------------------- popups ---
-- The working directory of the program in the focused terminal, or nil.
local function focused_dir()
  local result = rex.block.call("com.superlogical.terminal", "process", {})
  local foreground = result and result.foreground
  return foreground and foreground.cwd
end

-- Pull requests for the focused terminal's repository in gh-dash, in a
-- floating pane that closes when gh-dash exits. Uses the PR sections in
-- ~/.config/gh-dash/herdr.yml when that file exists.
local pr_dash = [[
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
]]

rex.action{
  name  = "github_prs",
  title = "GitHub Pull Requests",
  run   = function(ctx)
    -- Without a known directory Rex would start in $HOME, which could be the
    -- wrong repository; start in / instead so the popup says it can't open.
    local dir = focused_dir()
    if dir == nil or dir == "" then dir = "/" end
    local _, err = rex.session.new_layer{
      bounds = { 0.05, 0.05, 0.9, 0.9 },
      focus  = true,
      layout = rex.layout.block{
        flavor  = "com.superlogical.terminal.shell",
        options = { command = { "/bin/sh", "-c", pr_dash }, cwd = dir },
      },
    }
    if err ~= nil then error(err, 0) end
  end,
}
rex.bind(prefix .. ">p", "github_prs")

-- One persistent Codex terminal per tab. Rediscover it after config reloads.
local agent_label = "Codex (popup)"
rex.action{
  name = "toggle_codex",
  title = "Toggle Codex",
  run = function()
    local view, err = rex.session.view{}
    if not view then error(err, 0) end
    for _, window in ipairs(view.windows) do
      if window.window_id == view.active_window_id then
        for _, layer in ipairs(window.layers) do
          if layer.kind == "floating" then
            for _, block in ipairs(layer.blocks) do
              if block.label == agent_label then
                local hide = block.block_id == window.focused_block_id
                local _, state_err = rex.session.set_layer_state{
                  layer_id = layer.layer_id,
                  state = hide and "minimized" or "normal",
                  focus = not hide,
                }
                if state_err then error(state_err, 0) end
                return
              end
            end
          end
        end
      end
    end

    local process = rex.block.call("com.superlogical.terminal", "process", {})
    local cwd = process and process.foreground and process.foreground.cwd
    if not cwd or cwd == "" then error("Cannot determine the project directory for Codex", 0) end
    local _, open_err = rex.session.new_layer{
      window_id = view.active_window_id,
      bounds = { 0.03, 0.23, 0.94, 0.74 },
      focus = true,
      layout = rex.layout.block{
        label = agent_label,
        flavor = "com.superlogical.terminal.shell",
        options = { command = { "codex" }, cwd = cwd },
      },
    }
    if open_err then error(open_err, 0) end
  end,
}
rex.bind(prefix .. ">a", "toggle_codex")

-------------------------------------------------------------------- keys ---
-- Match Ghostty's Cmd+H/L forwarding for Neovim and other terminal apps.
rex.bind("cmd+h", "pane.send_key", { key = "alt+h" })
rex.bind("cmd+l", "pane.send_key", { key = "alt+l" })

-- Reload this file from inside Rex.
rex.bind(prefix .. ">r", "client.config.reload")
-- Send one literal ctrl+a to the focused terminal.
rex.bind(prefix .. ">ctrl+a", "pane.send_key", { key = "ctrl+a" })

-- Personal overlay (absent on work Macs).
pcall(require, "personal")
