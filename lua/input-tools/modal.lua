local context = require("base_tools.context").new("input-tools.nvim")
local api = vim.api

local controller = require("base_tools.input").new({
  filetype = "input-tools-input",
  escape_to_normal = true,
  setup_highlights = function(reset)
    require("input-tools.highlights").setup(reset)
  end,
  setup_buffer = function(buf, opts)
    if opts.completion and opts.completion ~= "" then
      vim.b[buf].input_tools_completion = true
      local blink = package.loaded["input-tools.blink"]
      vim.b[buf].completion = blink and blink.buffer_enabled() or false
    end
  end,
  accept_completion = function(buf)
    local blink = package.loaded["blink.cmp"]
    if blink and vim.b[buf].completion and blink.is_menu_visible() then
      if not blink.accept() then
        blink.hide()
      end
      return true
    end
    return false
  end,
  on_layout = function(layout)
    local view = package.loaded["input-tools.view"]
    if not layout or not (view and view.cursor and api.nvim_win_is_valid(view.cursor.win)) then
      require("input-tools.events").set(layout)
    end
  end,
})

local M = {
  cancel = controller.cancel,
  get_layout = controller.get_layout,
  get_window = controller.get_window,
  refresh = controller.refresh,
}

function M.open(opts, on_done, config)
  local layout = require("input-tools.layout")
  local style = layout.style(config or require("input-tools.config").resolve(), "input", opts)
  local options = vim.tbl_extend("force", {}, opts, {
    context = context,
    style = vim.tbl_extend("force", { row = false }, style, {
      winhighlight = "Normal:InputToolsNormal,FloatBorder:InputToolsBorder,FloatTitle:InputToolsTitle",
      prompt_group = "InputToolsPrompt",
      error_group = "InputToolsError",
      hint_group = "InputToolsHint",
    }),
  })
  return controller.open(options, on_done)
end

return M
