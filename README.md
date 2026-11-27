# input-tools.nvim

A floating command-line UI that keeps Neovim editing and completion.

![Native forward search for timeout_ms](docs/screenshots/search.png)

## Features

- Use native commands, search, history and completion in floating windows.
- Handle prompts, choices and confirmations beside the source.
- Integrate optional Vim-mode inputs and notification-tools messages.

## Requirements

Neovim **0.12+**. Requires [base-tools.nvim](https://github.com/Jacky-Lzx/base-tools.nvim) 0.1.x. Use one external command-line UI at a time.

## Installation

With lazy.nvim:

```lua
{
  "Jacky-Lzx/input-tools.nvim",
  main = "input-tools",
  dependencies = { "Jacky-Lzx/base-tools.nvim" },
  opts = {},
}
```

Or put this repository and its required dependencies on `runtimepath`, then call:

```lua
require("input-tools").setup({})
```

## Usage

```vim
:InputToolsInfo
```

Press `:`, `/` or `?` to use the floating command line with native editing,
history and completion. Other interactive prompts retain their native meanings.

Callers can prefill an editable input and select just one fragment:

```lua
require("input-tools").input({
  vim_mode = true,
  default = { "src/", { text = "old_name", selected = true }, ".lua" },
}, function(value)
  -- Typing new_name and confirming returns "src/new_name.lua".
end)
```

The selected fragment starts with the cursor at its beginning. Use
`cursor = "end"` on that fragment for the other end, or a `{ cursor = true }`
marker in an unselected default to position the insertion cursor.

Vim inputs also accept `validate` for in-place correction, `on_change` for
revision-scoped previews, `hints = true` for mode-aware keys, and a `history`
key for isolated session history. Opt into `multiline = true` to use Enter for
newlines and Ctrl-S to confirm. See the reference for async feedback and
cancellation contracts; these options do not replace `vim.ui.input`.

## Documentation

- [Complete reference](doc/input-tools.txt) — `:help input-tools`.
- [Workflow and integration guide](doc/guide.md).
- [More screenshots](doc/gallery.md).
- Diagnose availability with `:checkhealth input-tools`.
- [Scenario checks and screenshot reproduction](docs/workflows.md).

## Development

Run from the repository root:

```sh
python3 tests/run.py unit --filter docs
python3 tests/run.py default
```

See [the test workflow](tests/README.md) for dependencies, optional suites and
retained failure evidence. Local development overrides belong in your package
manager configuration; public installation uses the repository above.

[License](LICENSE).
