-- Keymaps are automatically loaded on the VeryLazy event
-- Default keymaps that are always set: https://github.com/LazyVim/LazyVim/blob/main/lua/lazyvim/config/keymaps.lua
-- Add any additional keymaps here

local map = vim.keymap.set

-- Next Vim tab
map("n", "<Tab>", "<cmd>tabnext<CR>", { desc = "Next Tab" })
-- Previous Vim tab
map("n", "<S-Tab>", "<cmd>tabprevious<CR>", { desc = "Previous Tab" })

-- Ghostty sends Cmd+H/L as Alt+H/L. Follow LazyVim's H/L buffer order.
for _, modifier in ipairs({ "D", "M" }) do
  map("n", "<" .. modifier .. "-h>", "<cmd>BufferLineCyclePrev<CR>", { desc = "Prev Buffer" })
  map("n", "<" .. modifier .. "-l>", "<cmd>BufferLineCycleNext<CR>", { desc = "Next Buffer" })
end

map("x", "<leader>/", "gc", { remap = true, desc = "Toggle Comment" })
map("x", "<Tab>", ">gv", { desc = "Indent Selection" })
map("x", "<S-Tab>", "<gv", { desc = "Dedent Selection" })

-- Insert the type inlay hint nearest the cursor, with any imports it needs.
map("n", "<leader>ci", function()
  local method = "textDocument/inlayHint"
  local buf = vim.api.nvim_get_current_buf()
  local row, col = unpack(vim.api.nvim_win_get_cursor(0))
  local line = vim.api.nvim_get_current_line()
  local tick = vim.api.nvim_buf_get_changedtick(buf)

  -- Ask the server now: Neovim's cached hints can carry edits for older text.
  -- Without a supporting client the sync request would report an error or time out.
  local results, err = {}, nil
  if #vim.lsp.get_clients({ bufnr = buf, method = method }) > 0 then
    results, err = vim.lsp.buf_request_sync(buf, method, {
      textDocument = vim.lsp.util.make_text_document_params(buf),
      range = {
        start = { line = row - 1, character = 0 },
        ["end"] = { line = row, character = 0 },
      },
    }, 1000)
  end
  if not results then
    vim.notify("Type hint request failed: " .. (err or "unknown error"), vim.log.levels.WARN)
    return
  end
  -- Events run while waiting, so the edits may no longer match the buffer.
  if vim.api.nvim_get_current_buf() ~= buf or vim.api.nvim_buf_get_changedtick(buf) ~= tick then
    vim.notify("Buffer changed while requesting type hints; try again", vim.log.levels.WARN)
    return
  end

  local edits, encoding, distance
  for client_id, response in pairs(results) do
    local client = vim.lsp.get_client_by_id(client_id)
    for _, hint in ipairs(client and response.result or {}) do
      if
        hint.kind == 1 -- LSP InlayHintKind.Type
        and hint.position.line == row - 1
        and not vim.tbl_isempty(hint.textEdits or {})
      then
        -- LSP columns use the client's encoding; the cursor column is in bytes.
        local byte = vim.str_byteindex(line, client.offset_encoding, hint.position.character, false)
        local d = math.abs(byte - col)
        if not distance or d < distance then
          edits, encoding, distance = hint.textEdits, client.offset_encoding, d
        end
      end
    end
  end

  if not edits then
    vim.notify("No type hint to accept on this line", vim.log.levels.INFO)
    return
  end
  vim.lsp.util.apply_text_edits(edits, buf, encoding)
end, { desc = "Accept Type Hint" })
