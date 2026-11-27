-- Shared sizing/placement for native command lines and editable buffer inputs.
local shared = require("base_tools.input.layout")
local M = { screen = shared.screen, box = shared.box, input = shared.input }
local styles = setmetatable({}, { __mode = "k" })

-- Treat returned styles as immutable. Observe configuration mutations as well as
-- setup() replacement, but merge/copy only when the effective profile changes.
function M.style(config, kind, opts)
  local cache = styles[config]
  if not cache then
    cache = {}
    styles[config] = cache
  end
  local profile = config.profiles[kind] or {}
  local item = cache[kind]
  if
    not item
    or not vim.deep_equal(item.base, config.window)
    or not vim.deep_equal(item.profile, profile)
  then
    item = { base = vim.deepcopy(config.window), profile = vim.deepcopy(profile) }
    item.window = require("input-tools.config").window(config, kind)
    cache[kind] = item
  end
  opts = opts or {}
  if
    not item.style
    or item.title ~= opts.title
    or item.title_pos ~= opts.title_pos
    or item.width ~= opts.width
  then
    item.style = vim.tbl_extend("force", {}, item.window)
    for _, key in ipairs({ "title", "title_pos", "width" }) do
      if opts[key] ~= nil then
        item.style[key] = opts[key]
      end
    end
    item.title, item.title_pos, item.width = opts.title, opts.title_pos, opts.width
  end
  return item.style
end

return M
