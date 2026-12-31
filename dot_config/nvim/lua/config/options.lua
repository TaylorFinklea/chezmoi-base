vim.g.lazyvim_python_lsp = "basedpyright"

if vim.env.TMUX then
  vim.g.clipboard = "tmux"
end

vim.opt.guicursor:append("i:ver25-blinkwait500-blinkon500-blinkoff500")
