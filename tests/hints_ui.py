#!/usr/bin/env python3
"""Verify mode hints, feedback precedence and narrow/borderless rendering."""
import os
import signal
import time
from rpc import Capture


def main():
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('hint timeout')))
    signal.alarm(20)
    ui = Capture(os.environ.copy())

    def lua(code):
        return ui.request('nvim_exec_lua', [code, []])

    def rendered(text):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            lua('vim.cmd.redraw()')
            if text in ui.frames[-1]:
                return
        raise AssertionError(text + '\n' + ui.frames[-1])

    def keys(value):
        ui.request('nvim_input', [value])

    try:
        ui.request('nvim_ui_attach', [100, 30, {'rgb': True, 'ext_linegrid': True}])
        lua("vim.opt.rtp:prepend(vim.fn.getcwd());input=require('input-tools');h=input.input({vim_mode=true,hints=true,default={{text='name',selected=true}}},function(v) result=v;done=true end)")
        rendered('SELECT · Type: replace')
        keys('new')
        rendered('INSERT · Enter: confirm')
        keys('<Esc>')
        rendered('NORMAL · i: edit')
        keys('<CR>')
        assert lua('return result') == 'new'
        lua("input.setup({window={border='none'}});h=input.input({vim_mode=true,hints=true,on_change=function(s,c) ctx=c;c.set_status('Preview destination') end},function() end)")
        rendered('Preview destination')
        lua("ctx.set_error('Invalid destination')")
        rendered('Invalid destination')
        lua('ctx.set_error(nil);ctx.set_status(nil)')
        rendered('INSERT · Enter: confirm')
        ui.request('nvim_ui_try_resize', [18, 8])
        rendered('INSERT')
        lua("ctx.set_status(string.rep('长预览',10000))")
        rendered('…')
        assert lua('return #vim.api.nvim_buf_get_lines(input.get_layout().buf,0,-1,false)') == 1
        lua('h.cancel()')
        assert lua('return input.get_window()') is None
        assert lua("for _,w in ipairs(vim.api.nvim_list_wins()) do if vim.api.nvim_win_get_config(w).relative~='' then return false end end;return true")
        print('hint UI: mode transitions, error/preview precedence, narrow layout and borderless cleanup passed')
    finally:
        signal.alarm(0)
        ui.close()


if __name__ == '__main__':
    main()
