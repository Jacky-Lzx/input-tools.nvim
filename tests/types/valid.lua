local input = require("input-tools")
---@type input_tools.Config
local opts = {
  notifications = true,
  return_prompt = "show",
  window = { border = "rounded", max_width = 70, row = 3 },
  profiles = {
    confirm = { row = "center", min_width = 36, max_width = 64 },
    search = { width = 0.4, min_width = 20, col = -2, title = "Search", title_pos = "right" },
  },
  popupmenu = { enabled = false },
}
---@type input_tools.API
local api = input.setup(opts)
---@type input_tools.Status
local status = api.status()
---@type boolean
local enabled = api.is_enabled()
---@type input_tools.Layout|nil
local layout = api.get_layout()
---@type integer|nil
local window = api.get_window()
---@type input_tools.InputHandle|nil
local handle = api.input({
  title = "Project",
  title_pos = "center",
  position = "cursor",
  width = 32,
  vim_mode = true,
  default = { "src/", { text = "foo", selected = true, cursor = "end" }, ".lua" },
  completion = "file",
  validate = function(text)
    return text ~= "" or "Name required"
  end,
  change_delay = 20,
  hints = true,
  history = "api-test",
  multiline = true,
  on_change = function(text, ctx)
    ctx.set_status(text)
    ctx.set_error(nil)
    ctx.set_pending(false)
    return function()
      assert(not ctx.is_current())
    end
  end,
  highlight = function(text)
    return #text > 0 and { { 0, #text, "String" } } or {}
  end,
  scope = "cursor",
}, function(value)
  if value then
    assert(type(value) == "string")
  end
end)
if handle then
  handle.cancel()
end
api.input({ vim_mode = true, default = { "src/", { cursor = true }, "foo.lua" } }, function() end)
api.disable()
api.enable()
api.toggle()
api.sync_notifications()
api.teardown()
return { status = status, enabled = enabled, window = window, layout = layout }
