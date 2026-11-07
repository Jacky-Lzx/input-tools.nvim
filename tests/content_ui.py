#!/usr/bin/env python3
"""Exercise composed defaults through the real UI and native Select editing."""
import os
import signal
import time
from rpc import Capture


def main():
    def timeout(*_):
        raise TimeoutError('composed input UI test timed out')
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(30)
    ui = Capture(os.environ.copy())

    def lua(code):
        return ui.request('nvim_exec_lua', [code, []])

    def wait(expression):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if lua('return ' + expression):
                return
        raise AssertionError(expression + '\n' + (ui.frames[-1] if ui.frames else 'no frame'))

    def keys(value):
        ui.request('nvim_input', [value])

    def open_default(expression, mode='s', burst=''):
        keys(':lua open_default(' + expression + ')<CR>' + burst)
        wait("input.get_layout()~=nil and vim.fn.mode()==" + repr(mode))
        assert lua('return vim.api.nvim_get_current_win()==input.get_window()')

    def text_is(value):
        return 'table.concat(vim.api.nvim_buf_get_lines(0,0,-1,false),"\\n")==' + repr(value)

    def closed(expected, action='<CR>'):
        keys(action)
        wait('done==request_id')
        assert lua('return value') == expected
        assert lua('return callback_mode') == 'n'
        assert lua('return callback_win==source_win and vim.api.nvim_get_current_win()==source_win')
        assert lua('return vim.deep_equal(vim.api.nvim_win_get_cursor(source_win),source_cursor)')
        assert lua('return vim.deep_equal(vim.api.nvim_buf_get_lines(source_buf,0,-1,false),original)')
        assert lua('return input.get_layout()') is None
        assert lua("for _,b in ipairs(vim.api.nvim_list_bufs()) do if vim.bo[b].filetype=='input-tools-input' then return false end end; return true")

    selected = "{'src/',{text='old_name',selected=true},'.lua'}"
    try:
        ui.request('nvim_ui_attach', [100, 32, {'rgb': True, 'ext_linegrid': True}])
        lua("vim.opt.rtp:prepend(vim.fn.getcwd()); input=require('input-tools'); input.setup({window={row=3}}); "
            "vim.api.nvim_set_hl(0,'Visual',{bg=0xa43d72}); original={'source line','second line'}; "
            "vim.api.nvim_buf_set_lines(0,0,-1,false,original); vim.api.nvim_win_set_cursor(0,{2,5}); "
            "source_win=vim.api.nvim_get_current_win();source_buf=vim.api.nvim_get_current_buf();source_cursor=vim.api.nvim_win_get_cursor(0); "
            "function open_default(d) request_id=(request_id or 0)+1;local id=request_id;done=false;local saved=vim.deepcopy(d);handle=input.input({vim_mode=true,title='Name',prompt='File: ',default=d},function(v) "
            "value=v;callback_win=vim.api.nvim_get_current_win();callback_mode=vim.fn.mode();done=id end);assert(vim.deep_equal(d,saved)) end")

        open_default(selected)
        assert lua('return vim.api.nvim_win_get_cursor(0)') == [1, 4]
        wait("input.get_layout().cursor.col>=0")
        lua('vim.cmd.redraw()')
        rows = [row for row in ui.grid if 'src/old_name.lua' in ''.join(cell[0] for cell in row)]
        assert rows, ui.frames[-1]
        row = rows[0]
        start = ''.join(cell[0] for cell in row).index('src/old_name.lua')
        # The native cursor covers the first selected character; remaining
        # characters carry Visual attributes in the rendered line grid.
        assert ui.cursor[2] == start + 4, ui.cursor
        assert all(ui.attrs[row[start+i][1]].get('background') == 0xa43d72 for i in range(5, 12)), row
        assert all(ui.attrs[row[start+i][1]].get('background') != 0xa43d72 for i in (0, 3, 12, 15)), row
        keys('new_name')
        wait(text_is('src/new_name.lua'))
        keys('<Esc>u')
        wait(text_is('src/old_name.lua'))
        keys('<C-r>')
        wait(text_is('src/new_name.lua'))
        closed('src/new_name.lua')

        # Native selection settings, both orientations, Unicode and newlines.
        for option in ('inclusive', 'exclusive', 'old'):
            lua('vim.o.selection=' + repr(option))
            for orientation in ('start', 'end'):
                open_default("{'前缀/',{text='你好🙂',selected=true,cursor='" + orientation + "'},'.tex'}")
                assert lua('return vim.api.nvim_win_get_cursor(0)') == [1, 7 if orientation == 'start' else (17 if option == 'exclusive' else 13)]
                keys('替换')
                wait(text_is('前缀/替换.tex'))
                closed('前缀/替换.tex')
        for option in ('inclusive', 'exclusive', 'old'):
            lua('vim.o.selection=' + repr(option))
            for orientation in ('start', 'end'):
                for fragment in ('a\\nb', '\\n', 'a\\n', '\\nb', '\\n\\n'):
                    open_default("{'pre',{text='" + fragment + "',selected=true,cursor='" + orientation + "'},'tail'}")
                    keys('X')
                    wait(text_is('preXtail'))
                    wait('vim.o.selection==' + repr(option))
                    closed('preXtail')
        lua("vim.o.selection='inclusive'")
        open_default("{'pre',{text='a\\nb',selected=true},'tail'}")
        ui.request('nvim_paste', ['P\nQ', True, -1])
        wait(text_is('preP\nQtail'))
        closed('preP\nQtail')
        for option in ('inclusive', 'exclusive', 'old'):
            lua('vim.o.selection=' + repr(option))
            for fragment in ('all', 'all\\n', '\\n'):
                open_default("{{text='" + fragment + "',selected=true}}")
                keys('X')
                wait(text_is('X'))
                closed('X')
        lua("vim.o.selection='inclusive'")

        # Unchanged confirmation, Esc to Normal, and cancellation while selected.
        open_default(selected)
        closed('src/old_name.lua')
        open_default(selected)
        keys('<Esc>')
        wait("vim.fn.mode()=='n'")
        assert not lua('return done')
        closed(None, '<Esc>')
        open_default(selected)
        closed(None, '<C-c>')
        open_default(selected)
        lua('handle.cancel();handle.cancel()')
        wait('done')
        closed(None, '')
        open_default(selected)
        lua('input.disable()')
        wait('done')
        closed(None, '')
        open_default(selected)  # Also supported without the global renderer.
        keys('X')
        wait(text_is('src/X.lua'))
        closed('src/X.lua')
        lua('input.enable()')

        open_default(selected)
        lua('vim.api.nvim_win_close(input.get_window(),true)')
        closed(None, '')
        lua("open_default({'pre',{text='name',selected=true},'tail'});handle.cancel();handle.cancel()")
        closed(None, '')
        # Select startup must also work when a caller was already inserting.
        keys('i')
        wait("vim.fn.mode()=='i'")
        lua('open_default(' + selected + ')')
        wait("vim.fn.mode()=='s'")
        closed('src/old_name.lua')

        lua("vim.o.selection='old'")
        open_default("{'pre',{text='\\n',selected=true},'tail'}")
        closed('pre\ntail')
        assert lua('return vim.o.selection') == 'old'
        open_default("{'pre',{text='\\n',selected=true},'tail'}")
        closed(None, '<C-c>')
        assert lua('return vim.o.selection') == 'old'
        lua("vim.o.selection='inclusive'")

        # Cursor markers address boundaries, including empty and multiline text.
        for default, expected, point in (
            ("{{cursor=true},'name'}", 'Xname', [1, 0]),
            ("{'pre/',{cursor=true},'name'}", 'pre/Xname', [1, 4]),
            ("{'name',{cursor=true}}", 'nameX', [1, 4]),
            ("{'前缀\\n',{cursor=true},'你好'}", '前缀\nX你好', [2, 0]),
            ("{'pre',{text='',selected=true},'tail'}", 'preXtail', [1, 3]),
            ("{}", 'X', [1, 0]),
        ):
            open_default(default, 'i')
            assert lua('return vim.api.nvim_win_get_cursor(0)') == point
            keys('X')
            wait(text_is(expected))
            closed(expected)

        # Pending keystrokes replace the fragment without a deferred setup race.
        open_default(selected, 'i', 'burst')
        wait(text_is('src/burst.lua'))
        closed('src/burst.lua')

        # Bad requests must leave an existing input and caller-owned tables intact.
        open_default(selected)
        lua("local win=input.get_window(); "
            "assert(not pcall(input.input,{vim_mode=true,default={{text='a',selected=true},{text='b',selected=true}}},function() end)); "
            "assert(win==input.get_window())")
        closed('src/old_name.lua')
        # Replacing a Select-mode window exits selection before restoring focus.
        open_default(selected)
        lua("open_default({'next/',{text='name',selected=true},'.tex'})")
        wait("input.get_window()~=nil and vim.fn.mode()=='s'")
        keys('X')
        wait(text_is('next/X.tex'))
        closed('next/X.tex')
        print('composed input UI: rendered selection, active ends, replacement, Unicode, multiline, paste, undo, cursor markers, burst input and lifecycle passed')
    finally:
        signal.alarm(0)
        ui.close()


if __name__ == '__main__':
    main()
