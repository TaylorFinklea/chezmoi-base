"""Two-row Codex statusline: newline-delimited MCP over stdio, stdlib only.

Row one shows the workspace and model, context and weekly gauges, then the
thread name and path. Row two shows agent state, thread tokens and estimated
cost, then permissions, approval mode and version. Each row spreads its groups of
related fields across the footer. Fields without data are hidden, as are groups
left empty. Only version 1 UI extension features are used.
"""

import json
import math
import os
import subprocess
import sys
import time


# Customize: remove, reorder or regroup fields, then restart the MCP server.
# Each inner tuple is one group; a group of one needs its trailing comma.
ROW_ONE = (
    ("directory", "branch", "model"),
    ("context", "weekly"),
    ("thread_name", "path"),
)
ROW_TWO = (
    ("state",),
    ("thread_tokens", "cost"),
    ("permissions", "approval", "version"),
)
GROUP_GAP, FIELD_GAP = 4, 2  # minimum columns between groups, and within one
EDGE_PADDING = 1  # columns before a row's first field and after its last
SHOW_EFFORT = True  # reasoning level next to the model
SHOW_PROGRESS_BAR = True
SHOW_CONTEXT_COUNT = True  # used tokens after the context bar
SHOW_RESET_TIME = True
BAR_WIDTH = 5
WARN_AT, DANGER_AT = 50, 80  # percent used: mint, then gold, then coral
FIELD_MAX, THREAD_NAME_MAX = 40, 24  # characters

# Neon Arcade Blue; the Zed theme is canonical.
BACKGROUND, SURFACE = "#0D0D15", "#1A1A28"
TEXT, MUTED, SUBDUED = "#D8DCF0", "#B8BCD8", "#9397B5"
BLUE, MINT, PURPLE, CYAN = "#4F9CFF", "#3DDC97", "#C774FF", "#2FD6E0"
GOLD, CORAL = "#FFD166", "#FF5370"

APPROVAL_LABELS = {
    "on-request": "Ask on request",
    "never": "Never ask",
    "untrusted": "Ask if untrusted",
    "granular": "Granular",
}
AUTO_REVIEW_LABEL = "Approve for me"

WEEK_MINUTES = 7 * 24 * 60

URI = "ui://codex-footer/statusline"
TOOL = {
    "name": "statusline",
    "title": "Codex Dashboard",
    "description": "Show workspace, model, state and usage in the Codex footer.",
    "inputSchema": {"type": "object", "properties": {}},
    "_meta": {
        "openai/ui": {"entrypoints": [{"type": "statusline", "resourceUri": URI}]}
    },
}


def number(value):
    """Return a finite, non-negative number, or None."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if math.isfinite(value) and value >= 0:
            return value
    return None


def visible_text(value, limit=FIELD_MAX, keep_end=False):
    """Collapse whitespace and shorten to the limit, as shown in the footer."""
    value = " ".join(str(value or "").split())
    if len(value) > limit:
        cut = limit - 1
        value = "…" + value[-cut:] if keep_end else value[:cut] + "…"
    return value


def label(value, color, limit=FIELD_MAX, keep_end=False):
    value = visible_text(value, limit, keep_end)
    if not value:
        return None
    return {"type": "text", "props": {"color": color}, "children": [value]}


def short_path(cwd):
    """Abbreviate the home directory to ~, but not paths that merely start like it."""
    path = cwd.rstrip("/") or cwd[:1]
    home = os.path.expanduser("~").rstrip("/")
    if home and (path == home or path.startswith(home + "/")):
        return "~" + path[len(home) :]
    return path


def approval_label(thread):
    """Name the reported approval mode, unless permissions already show it."""
    approval = thread.get("approval") or {}
    policy = approval.get("policy")
    text = APPROVAL_LABELS.get(policy)
    # Under "never" there are no requests for the reviewer to handle.
    if text and policy != "never" and approval.get("reviewer") == "auto-review":
        text = AUTO_REVIEW_LABEL
    shown = visible_text((thread.get("permissions") or {}).get("display_name"))
    return None if text and text.lower() in shown.lower() else text


def git_branch(cwd):
    """Read HEAD's branch name; this runs no hooks and touches no network."""
    if not cwd or not os.path.isabs(cwd):
        return None
    # Inherited GIT_DIR and friends would override the thread's own directory.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        result = subprocess.run(
            ["git", "-C", cwd, "symbolic-ref", "--quiet", "--short", "HEAD"],
            stdin=subprocess.DEVNULL,  # stdin carries the MCP stream
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            env=env,
            timeout=0.5,
        )
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    return result.stdout.decode("utf-8", "replace") if result.returncode == 0 else None


def compact(tokens):
    if tokens >= 1_000_000:
        return f"{tokens / 1_000_000:.1f}M"
    return f"{int(tokens // 1000)}k" if tokens >= 1000 else str(int(tokens))


def reset_label(epoch):
    """Format a future reset in local time, such as Tue 3:20p."""
    epoch = number(epoch)
    if epoch is None or epoch <= time.time():
        return None
    try:
        local = time.localtime(epoch)
        half = "p" if local.tm_hour >= 12 else "a"
        day = time.strftime("%a", local)
        return f"{day} {local.tm_hour % 12 or 12}:{local.tm_min:02d}{half}"
    except (OverflowError, ValueError, OSError):
        return None


def gauge(name, percent, suffix=None, remaining=False):
    """Show percent used, or percent left; the color always tracks usage."""
    percent = number(percent)
    if percent is None:
        return None
    shown = max(0, 100 - percent) if remaining else percent
    parts = [name, f"{shown:.0f}%"]
    if remaining:
        parts.append("left")
    if SHOW_PROGRESS_BAR:
        filled = min(BAR_WIDTH, int(shown * BAR_WIDTH / 100 + 0.5))
        parts.append("▓" * filled + "░" * (BAR_WIDTH - filled))
    if suffix:
        parts.append(suffix)
    color = MINT
    if percent >= WARN_AT:
        color = CORAL if percent >= DANGER_AT else GOLD
    return label(" ".join(parts), color, limit=FIELD_MAX + BAR_WIDTH)


def weekly_gauge(limits):
    for item in limits or []:
        # Other limits are separate allowances, never a stand-in for the main one.
        if item.get("limit_id") != "codex":
            continue
        for key in ("primary_limit", "secondary_limit"):
            window = item.get(key) or {}
            duration = number(window.get("window_minutes"))
            # Allow 5% because reported durations can be slightly off.
            if duration is None or abs(duration - WEEK_MINUTES) > WEEK_MINUTES * 0.05:
                continue
            reset = SHOW_RESET_TIME and reset_label(window.get("resets_at"))
            suffix = reset and f"→{reset}"
            result = gauge("7d", window.get("used_percent"), suffix, remaining=True)
            if result:
                return result
    return None


def render_field(name, state):
    thread = state.get("thread") or {}
    if name in ("directory", "branch", "path"):
        cwd = (thread.get("workspace") or {}).get("cwd") or ""
        if name == "directory":
            return label(os.path.basename(cwd.rstrip("/")) or cwd, BLUE)
        if name == "path":
            return label(short_path(cwd), BLUE, keep_end=True)
        branch = git_branch(cwd)
        return label(branch and f"⎇ {branch}", MINT)
    if name == "model":
        model = thread.get("model") or {}
        parts = [model.get("display_name"), SHOW_EFFORT and model.get("reasoning_level")]
        return label(" ".join(part for part in parts if part), PURPLE)
    if name == "state":
        return label((thread.get("agent") or {}).get("state"), CYAN)
    if name == "permissions":
        permissions = thread.get("permissions") or {}
        # "disabled" means no sandbox at all, which Codex calls Full Access.
        color = CORAL if permissions.get("type") == "disabled" else MUTED
        return label(permissions.get("display_name"), color)
    if name == "approval":
        return label(approval_label(thread), MUTED)
    if name == "version":
        version = (state.get("app") or {}).get("cli_version")
        return label(version and f"Codex v{version}", SUBDUED)
    if name == "thread_name":
        return label(thread.get("name"), TEXT, THREAD_NAME_MAX)
    if name == "context":
        context = (thread.get("usage") or {}).get("context") or {}
        tokens = number(context.get("used_tokens")) if SHOW_CONTEXT_COUNT else None
        count = None if tokens is None else compact(tokens)
        # Without a percentage there is no gauge, but the count is still useful.
        return gauge("ctx", context.get("used_percentage"), count) or label(
            count and f"ctx {count}", MUTED
        )
    if name == "weekly":
        return weekly_gauge((state.get("account") or {}).get("rate_limits"))
    if name == "thread_tokens":
        total = (thread.get("usage") or {}).get("total") or {}
        # Input already includes cache reads and writes.
        sent = number(total.get("total_input_tokens"))
        received = number(total.get("output_tokens"))
        if sent is None or received is None:
            return None
        return label(f"thread {compact(sent + received)}", MUTED)
    if name == "cost":
        cost = (thread.get("usage") or {}).get("cost") or {}
        usd = number(cost.get("total_cost_usd"))
        return label(None if usd is None else f"est ${usd:.2f}", MUTED)
    return None


def row(children, gap, **props):
    props = {"gap": gap, "rowGap": 0, "wrap": "wrap", **props}
    return {"type": "row", "props": props, "children": children}


def pad(field, left=0, right=0):
    """Add spaces inside a label, since rows have no padding of their own."""
    field["props"]["preserveWhitespace"] = True
    field["children"] = [" " * left + field["children"][0] + " " * right]


def render(state):
    """Return the UI tree for this resource read's thread."""
    rows = []
    for names, background in ((ROW_ONE, SURFACE), (ROW_TWO, BACKGROUND)):
        groups = []
        for group in names:
            fields = [field for name in group if (field := render_field(name, state))]
            if fields:
                groups.append(row(fields, FIELD_GAP))
        if groups:
            pad(groups[0]["children"][0], left=EDGE_PADDING)
            pad(groups[-1]["children"][-1], right=EDGE_PADDING)
            rows.append(row(groups, GROUP_GAP, justify="between", background=background))
    return {"type": "col", "props": {"gap": 0}, "children": rows} if rows else None


def respond(method, params):
    if method == "initialize":
        return {
            "protocolVersion": "2025-06-18",
            "capabilities": {"tools": {}, "resources": {}},
            "serverInfo": {"name": "codex-footer", "version": "1.0"},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [TOOL]}
    if method == "tools/call":
        if params.get("name") != TOOL["name"]:
            raise ValueError("Unknown tool name")
        return {
            "content": [{"type": "text", "text": f"The statusline resource is {URI}."}]
        }
    if method == "resources/list":
        return {
            "resources": [
                {"name": "footer", "uri": URI, "mimeType": "application/json"}
            ]
        }
    if method == "resources/templates/list":
        return {"resourceTemplates": []}
    if method == "resources/read":
        if params.get("uri") != URI:
            raise ValueError("Unknown resource URI")
        state = params.get("_meta", {}).get("com.openai/codex-statusline-state") or {}
        return {
            "contents": [
                {
                    "uri": URI,
                    "mimeType": "application/json",
                    "text": json.dumps(render(state), ensure_ascii=False),
                }
            ]
        }
    raise KeyError(method)


def main():
    for line in sys.stdin.buffer:
        reply = {"jsonrpc": "2.0", "id": None}
        try:
            request = json.loads(line)
            if not isinstance(request, dict) or not isinstance(
                request.get("method"), str
            ):
                reply["error"] = {"code": -32600, "message": "Invalid request"}
            elif "id" not in request:
                continue
            else:
                reply["id"] = request["id"]
                reply["result"] = respond(request["method"], request.get("params", {}))
        except json.JSONDecodeError:
            reply["error"] = {"code": -32700, "message": "Parse error"}
        except KeyError:
            reply["error"] = {"code": -32601, "message": "Method not found"}
        except (TypeError, ValueError, AttributeError):
            reply["error"] = {"code": -32602, "message": "Invalid parameters"}
        print(json.dumps(reply), flush=True)


if __name__ == "__main__":
    main()
