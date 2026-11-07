#!/usr/bin/env python3
"""Validate in place, including rendered errors and corrected submissions."""
import os
import signal
import time
from rpc import Capture


def main():
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('validation timeout')))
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

    def rendered(text):
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline:
            lua('vim.cmd.redraw()')
            if text in ui.frames[-1]:
                return
        raise AssertionError(text + '\n' + ui.frames[-1])

    try:
        ui.request('nvim_ui_attach', [100, 30, {'rgb': True, 'ext_linegrid': True}])
        lua("vim.opt.rtp:prepend(vim.fn.getcwd()); input=require('input-tools');calls=0;checks=0; "
            "function validator(s) checks=checks+1;if s=='' then return 'Name required' end;if s=='exists' or occupied then return 'Already exists' end;return true end; "
            "function open() h=input.input({vim_mode=true,width=32,validate=validator},function(v) calls=calls+1;result=v end) end;open()")
        wait("vim.fn.mode()=='i'")
        rendered('Name required')
        keys('exists<CR>')
        rendered('Already exists')
        assert lua('return calls') == 0
        assert lua('return vim.api.nvim_get_current_line()') == 'exists'
        keys('<C-u>new')
        wait("vim.api.nvim_get_current_line()=='new'")
        lua('occupied=true')  # Force confirmation to revalidate an unchanged draft.
        keys('<CR>')
        rendered('Already exists')
        assert lua('return calls') == 0
        lua('occupied=false')
        keys('<CR>')
        wait('calls==1')
        assert lua('return result') == 'new'
        assert lua('return input.get_window()') is None
        lua("input.setup({window={border='none',width=32}});open()")
        rendered('Name required')
        keys('<C-c>')
        wait('calls==2')
        assert lua('return result') is None
        assert lua("for _,w in ipairs(vim.api.nvim_list_wins()) do if vim.api.nvim_win_get_config(w).relative~='' then return false end end;return true")
        lua("h=input.input({vim_mode=true,default='bad',validate=function() error('validator exploded') end},function() calls=calls+1 end)")
        rendered('Validation failed:')
        keys('<CR>')
        assert lua('return calls') == 2
        keys('<C-c>')
        wait('calls==3')
        assert not lua("return pcall(input.input,{validate=function() return true end},function() end)")
        print('validation UI: visible errors, correction, confirmation recheck, borderless cleanup and callback errors passed')
    finally:
        signal.alarm(0)
        ui.close()


if __name__ == '__main__':
    main()
