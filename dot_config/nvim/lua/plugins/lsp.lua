return {
  {
    "mason-org/mason.nvim",
    opts = { ensure_installed = { "debugpy" } },
  },
  -- LSP Configuration
  {
    "neovim/nvim-lspconfig",
    opts = function(_, opts)
      opts.diagnostics = opts.diagnostics or {}
      opts.diagnostics.update_in_insert = true

      local virtual_text = opts.diagnostics.virtual_text
      opts.diagnostics.virtual_text = function(_, bufnr)
        local filetype = vim.bo[bufnr].filetype
        if filetype == "markdown" or filetype == "markdown.mdx" then
          return false
        end
        return virtual_text
      end

      opts.servers = vim.tbl_deep_extend("force", opts.servers or {}, {
        -- Python
        basedpyright = {
          settings = {
            basedpyright = {
              analysis = {
                typeCheckingMode = "standard",
              },
            },
          },
        },

        -- Rust
        rust_analyzer = {
          settings = {
            ["rust-analyzer"] = {
              cargo = {
                allFeatures = true,
              },
              checkOnSave = {
                command = "clippy",
              },
            },
          },
        },

        -- Nix (does not require the Nix package manager)
        rnix = {},

        -- TypeScript/JavaScript
        ts_ls = {},

        -- SQL
        sqls = {},
      })
    end,
  },
}
