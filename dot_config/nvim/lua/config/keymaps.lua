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
