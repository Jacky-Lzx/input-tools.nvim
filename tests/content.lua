vim.opt.rtp:prepend(vim.fn.getcwd())
local content = require("base_tools.input.content")
local input = require("input-tools")
local function eq(expected, actual)
  assert(vim.deep_equal(expected, actual), vim.inspect({ expected = expected, actual = actual }))
end

eq({ lines = { "" }, cursor = { 1, 0 } }, content.resolve(nil))
eq(content.resolve(""), content.resolve({}))
eq({ lines = { "foo" }, cursor = { 1, 3 } }, content.resolve("foo"))
eq(content.resolve("src/name.lua"), content.resolve({ "src/", { text = "name" }, ".lua" }))
eq({
  lines = { "src/name.lua" },
  cursor = { 1, 12 },
  selection = { first = 4, last = 8, cursor = "start" },
}, content.resolve({ "src/", { text = "name", selected = true }, ".lua" }))
eq(
  { lines = { "前缀", "你好🙂.tex" }, cursor = { 2, 0 } },
  content.resolve({ "前缀\n", { cursor = true }, "你好🙂.tex" })
)
eq(
  { lines = { "a", "b" }, cursor = { 2, 0 } },
  content.resolve({ "a\n", { text = "", selected = true, cursor = "end" }, "b" })
)

local invalid = {
  42,
  { text = "not a list" },
  { [1] = "a", [3] = "b" },
  { false },
  { {} },
  { { text = 3 } },
  { { text = "a", selected = "yes" } },
  { { text = "a", cursor = "start" } },
  { { text = "a", selected = true, cursor = true } },
  { { text = "a", selected = true, cursor = "middle" } },
  { { text = "a", selected = true }, { text = "b", selected = true } },
  { { cursor = true }, { cursor = true } },
  { { cursor = true }, { text = "", selected = true } },
  { { text = "", selected = true }, { cursor = true } },
}
for _, value in ipairs(invalid) do
  assert(not pcall(content.resolve, value), vim.inspect(value))
end
local ok, err = pcall(input.input, { default = { "native" } }, function()
  error("invalid native input must not call the callback")
end)
assert(not ok and tostring(err):find("composed defaults require vim_mode=true", 1, true))
print("composed defaults: text, positions, selection and validation passed")
