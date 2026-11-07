#!/usr/bin/env python3
"""Check callback ordering against pending input and reentrant callers."""
import os
import signal
import time
from rpc import Capture


def main():
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('lifecycle timeout')))
    signal.alarm(20)
    ui = Capture(os.environ.copy())

    def lua(code):
        return ui.request('nvim_exec_lua', [code, []])

    def wait(expression):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            if lua('return ' + expression):
                return
        raise AssertionError(expression + '\n' + ui.frames[-1])

    def keys(value):
        ui.request('nvim_input', [value])

    try:
        ui.request('nvim_ui_attach', [100, 30, {'rgb': True, 'ext_linegrid': True}])
        lua("vim.opt.rtp:prepend(vim.fn.getcwd());input=require('input-tools'); "
            "vim.api.nvim_buf_set_lines(0,0,-1,false,{'source','second line'});vim.api.nvim_win_set_cursor(0,{2,4}); "
            "source_win=vim.api.nvim_get_current_win();original=vim.api.nvim_buf_get_lines(0,0,-1,false); "
            "vim.keymap.set('n','<F7>',function() after={done, vim.api.nvim_get_current_win()==source_win} end)")
        for mode in ('insert', 'normal', 'select'):
            default = "{{text='old',selected=true}}" if mode == 'select' else "'old'"
            lua("done=false;after=nil;h=input.input({vim_mode=true,default=" + default + "},function(v) assert(vim.fn.mode()=='n');assert(vim.api.nvim_get_current_win()==source_win);value=v;done=true end)")
            wait("vim.fn.mode()=='" + ('s' if mode == 'select' else 'i') + "'")
            if mode == 'normal':
                keys('<Esc>')
                wait("vim.fn.mode()=='n'")
            keys('<CR><F7>')
            wait('done and after~=nil')
            assert lua('return after') == [True, True], (mode, lua('return after'))
            assert lua('return value') == 'old'
            assert lua('return vim.api.nvim_win_get_cursor(0)') == [2, 4]
        lua("count=0;h=input.input({vim_mode=true,default='first'},function(v) count=count+1;input.input({vim_mode=true,default='second'},function(r) count=count+1 end) end)")
        wait("vim.fn.mode()=='i'")
        keys('<CR>')
        wait("count==1 and vim.api.nvim_get_current_line()=='second' and vim.fn.mode()=='i'")
        keys('<C-c>')
        wait('count==2 and not input.get_window()')
        lua("input.input({vim_mode=true,default='queue-root'},function() local q=input.input({vim_mode=true,default='never-opened'},function(v) assert(v==nil);input.input({vim_mode=true,default='after-cancel'},function() end) end);q.cancel() end)")
        wait("vim.fn.mode()=='i'")
        keys('<CR>')
        wait("input.get_window()~=nil and vim.api.nvim_get_current_line()=='after-cancel' and vim.fn.mode()=='i'")
        keys('<C-c>')
        wait('not input.get_window()')
        assert lua('return vim.deep_equal(vim.api.nvim_buf_get_lines(0,0,-1,false),original)')
        print('lifecycle UI: callbacks precede source keys, restore mode/cursor, and support reentrant input')
    finally:
        signal.alarm(0)
        ui.close()


if __name__ == '__main__':
    main()
