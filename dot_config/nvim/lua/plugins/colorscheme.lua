return {
  "folke/tokyonight.nvim",
  lazy = true,
  opts = {
    style = "night",
    on_colors = function(colors)
      colors.bg = "#0D0D15"
      colors.bg_dark = "#0D0D15"
      colors.bg_float = "#1A1A28"
      colors.bg_highlight = "#2C2C4A"
      colors.bg_popup = "#1A1A28"
      colors.bg_sidebar = "#1A1A28"
      colors.bg_statusline = "#1A1A28"
      colors.bg_visual = "#2C2C4A"
      colors.bg_search = "#FFD166"
      colors.fg = "#D8DCF0"
      colors.fg_dark = "#B8BCD8"
      colors.comment = "#5C5E78"
      colors.black = "#1A1A28"
      colors.terminal_black = "#5C5E78"
      colors.blue = "#4F9CFF"
      colors.cyan = "#2FD6E0"
      colors.green = "#3DDC97"
      colors.orange = "#FFD166"
      colors.magenta = "#C774FF"
      colors.purple = "#C774FF"
      colors.red = "#FF5370"
      colors.yellow = "#FFD166"
      colors.terminal.black = "#1A1A28"
      colors.terminal.black_bright = "#5C5E78"
      colors.terminal.white = "#B8BCD8"
      colors.terminal.white_bright = "#F0F2FF"
    end,
    on_highlights = function(hl, colors)
      hl.Search = { fg = colors.bg, bg = colors.bg_search }
    end,
  },
}
