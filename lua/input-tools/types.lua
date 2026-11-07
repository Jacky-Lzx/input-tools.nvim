---@meta

---@class input_tools.WindowConfig
---@field border? 'rounded'|'single'|'double'|'solid'|'none'|''
---@field width? number Content width in cells, or fraction of editor columns in (0, 1].
---@field min_width? integer Minimum requested content width, limited by the screen.
---@field max_width? integer Maximum content width in display cells.
---@field col? integer Horizontal offset from center, clamped to the screen.
---@field title? string|false Optional upper border title.
---@field title_pos? 'left'|'center'|'right' Title alignment; defaults to center.
---@field max_height? integer Maximum context/prompt rows.
---@field bottom? integer Bottom margin in display rows.
---@field row? integer|false|'center' Zero-based top offset, vertical center, or false for the bottom margin.
---@field winblend? integer Transparency, 0..100.
---@field zindex? integer Float stacking priority.

---@class input_tools.PopupmenuConfig
---@field border? 'rounded'|'single'|'double'|'solid'|'none'|''
---@field min_width? integer Minimum requested native menu width.
---@field align? 'frame'|'cursor' Command-line menu alignment; insert mode remains cursor-relative.
---@field scrollbar? boolean Show the visible range of a scrolling native menu.
---@field enabled? boolean Own the native command-line and insert-mode popup menus.
---@field max_height? integer Maximum visible completion items.
---@field max_width? integer Maximum menu content width in display cells.

---@class input_tools.Profiles
---@field command? input_tools.WindowConfig Colon commands.
---@field search? input_tools.WindowConfig Forward and backward search.
---@field input? input_tools.WindowConfig Native input() prompts.
---@field expression? input_tools.WindowConfig Nested expression input.
---@field confirm? input_tools.WindowConfig Interactive confirmation prompts.

---@class input_tools.Config
---@field notifications? boolean Join an already loaded notification-tools instance; defaults to true.
---@field return_prompt? 'auto'|'show' Acknowledge hit-enter automatically, or display it until answered.
---@field status? boolean Display externalized mode/showcmd/ruler status; defaults to true.
---@field window? input_tools.WindowConfig
---@field profiles? input_tools.Profiles Overrides merged over window for each input kind.
---@field popupmenu? input_tools.PopupmenuConfig

---@class input_tools.InputHandle
---@field cancel fun() Cancel a pending Vim-mode input (idempotent).

---@class input_tools.TextFragment
---@field text string Editable initial text.
---@field selected? boolean Select this fragment; at most one per default.
---@field cursor? 'start'|'end' Active end of a selected fragment; defaults to start.

---@class input_tools.CursorFragment
---@field cursor true Insert cursor at this boundary; cannot accompany a selected fragment.

---@class input_tools.ChangeContext
---@field is_current fun(): boolean Whether this draft is still active.
---@field set_error fun(message?: string): boolean Publish an error and block confirmation; nil clears it.
---@field set_status fun(message?: string): boolean Publish an informational preview; nil clears it.
---@field set_pending fun(pending: boolean): boolean Block confirmation during an asynchronous check.

---@class input_tools.InputOptions
---@field vim_mode? boolean Use a real editable buffer with native editing and selection; defaults to false.
---@field width? number Per-call content width in cells or a fraction in (0,1], bounded by the profile and screen.
---@field position? 'editor'|'cursor' Use the configured editor layout (default), or anchor near the caller's buffer cursor.
---@field title? string|false Per-call upper border title; false suppresses the profile title.
---@field title_pos? 'left'|'center'|'right' Per-call alignment; defaults to the input profile's title_pos.
---@field prompt? string Inline input prompt; omit for a title-only input.
---@field default? string|(string|input_tools.TextFragment|input_tools.CursorFragment)[] Initial value; fragment lists require vim_mode=true.
---@field completion? string Native input() completion specification; Vim mode uses completefunc/getcompletion.
---@field highlight? string|fun(text: string): [integer, integer, string][] Highlight callback/name returning sorted byte spans {start, exclusive_end, group}.
---@field validate? fun(text: string): boolean|string Vim mode: true accepts; false or an error string keeps the input open.
---@field on_change? fun(text: string, context: input_tools.ChangeContext): function? Vim mode: initial and changed drafts; optionally return a cancellation function.
---@field change_delay? integer Debounce on_change in milliseconds; defaults to 0. Confirmation flushes the latest draft.
---@field hints? boolean Show mode-aware editing hints when no error or preview is present; defaults to false. Vim mode only.
---@field history? string Opt-in session history key; Up/Down browse in single-line inputs, Ctrl-Up/Down in either input mode.
---@field multiline? boolean In Insert/Select, Enter inserts a newline; Ctrl-S confirms from any mode. Defaults to false. Vim mode only.
---@field scope? string Accepted for vim.ui.input provider compatibility; layout follows profiles.input.

---@class input_tools.ScreenPosition
---@field row integer Zero-based screen row.
---@field col integer Zero-based screen column; text origin can be negative while scrolling.

---@class input_tools.Layout
---@field vim_mode? boolean True for the editable Vim-mode float.
---@field win integer Visible input window ID.
---@field buf integer Input buffer ID.
---@field kind 'command'|'search'|'input'|'expression'|'confirm'
---@field editable boolean Native editing engine is awaiting input.
---@field row integer Zero-based outer frame row.
---@field col integer Zero-based outer frame column.
---@field width integer Content width in display cells.
---@field height integer Content height in display cells.
---@field outer_width integer Width including border.
---@field outer_height integer Height including border.
---@field border { top: integer, right: integer, bottom: integer, left: integer }
---@field text input_tools.ScreenPosition Native text origin, adjusted for scrolling.
---@field cursor input_tools.ScreenPosition Actual cursor position on screen.

---@class input_tools.BlinkStatus
---@field loaded boolean Whether Blink is already loaded.
---@field visible boolean Whether its completion menu is visible.
---@field adapter boolean Whether the outer-frame callback is active.

---@class input_tools.Status
---@field enabled boolean Whether input-tools owns its UI subscription.
---@field notifications boolean Whether it has an active notification-tools message handle.
---@field window? integer Visible input window.
---@field layout? input_tools.Layout Current layout snapshot.
---@field blink input_tools.BlinkStatus
---@field last_error? string Last renderer failure; cleared by successful setup.
