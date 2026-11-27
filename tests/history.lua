vim.opt.rtp:prepend(vim.fn.getcwd())
local history = require("base_tools.input.history")
for i = 1, 60 do
  history.add("first", tostring(i))
end
assert(#history.get("first") == 50)
assert(history.get("first")[1] == "60" and history.get("first")[50] == "11")
history.add("first", "30")
assert(#history.get("first") == 50 and history.get("first")[1] == "30")
local copy = history.get("first")
copy[1] = "mutated"
assert(history.get("first")[1] == "30")
history.add("first", "")
history.add("first", string.rep("x", 8193))
assert(#history.get("first") == 50)
assert(#history.get("other") == 0)
for i = 1, 50 do
  history.add("key" .. i, "entry")
end
assert(#history.get("first") == 0 and #history.get("key50") == 1)
print("history: isolation, bounded values/groups, deduplication and immutable snapshots passed")
