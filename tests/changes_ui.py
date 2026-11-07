#!/usr/bin/env python3
"""Exercise draft notifications, cancellation and stale async feedback."""
import os
import signal
import time
from rpc import Capture


def main():
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('change timeout')))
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
        lua("vim.opt.rtp:prepend(vim.fn.getcwd());input=require('input-tools');calls=0;cancels=0;contexts={}; "
            "function change(s,ctx) contexts[s]=ctx;ctx.set_pending(true);ctx.set_status('Target: '..s);return function() assert(not ctx.is_current());cancels=cancels+1 end end; "
            "h=input.input({vim_mode=true,on_change=change},function(v) calls=calls+1;result=v end)")
        wait("contexts['']~=nil and vim.fn.mode()=='i'")
        keys('first')
        wait("contexts.first~=nil")
        assert not lua("return contexts[''].is_current()")
        assert not lua("return contexts[''].set_error('late error')")
        keys('<CR>')
        assert lua('return calls') == 0
        lua("contexts.first.set_pending(false);contexts.first.set_error('Unavailable')")
        keys('<CR>')
        assert lua('return calls') == 0
        assert lua('return input.get_window()') is not None
        keys('<C-u>second')
        wait('contexts.second~=nil')
        assert not lua("return contexts.first.set_status('stale preview')")
        lua('contexts.second.set_pending(false)')
        keys('<CR>')
        wait('calls==1')
        assert lua('return result') == 'second'
        assert not lua("return contexts.second.set_error('closed')")
        assert lua('return cancels') == 3
        # Confirmation flushes a debounced latest draft instead of bypassing it.
        lua("seen={};h=input.input({vim_mode=true,change_delay=3000,on_change=function(s,ctx) seen[#seen+1]=s end},function(v) calls=calls+1;result=v end)")
        wait("vim.fn.mode()=='i'")
        keys('burst<CR>')
        wait('calls==2')
        assert lua('return result') == 'burst'
        assert lua('return seen') == ['burst']
        lua("h=input.input({vim_mode=true,on_change=function() error('failed change') end},function() calls=calls+1 end)")
        wait("input.get_window()~=nil and vim.fn.mode()=='i'")
        keys('<CR>')
        assert lua('return calls') == 2
        keys('<C-c>')
        wait('calls==3')
        # A reentrant handler must not leave an uncancelled task behind.
        lua("h=input.input({vim_mode=true,on_change=function() input.input({vim_mode=true,default='replacement'},function() end);return function() reentrant_cancelled=true end end},function() end)")
        wait("reentrant_cancelled and vim.api.nvim_get_current_line()=='replacement' and vim.fn.mode()=='i'")
        keys('<C-c>')
        wait('not input.get_window()')
        lua("vim.notify=function(message) assert(vim.bo.filetype~='input-tools-input');cancel_notice=message end; "
            "input.input({vim_mode=true,on_change=function() cancel_ready=true;return function() error('cancel failed') end end},function() cancel_done=true end)")
        wait("cancel_ready and vim.fn.mode()=='i'")
        keys('<C-c>')
        wait('cancel_done and cancel_notice~=nil and not input.get_window()')
        print('change UI: revisions, async errors/pending, cancellation, stale guards, debounce flush and reentrancy passed')
    finally:
        signal.alarm(0)
        ui.close()


if __name__ == '__main__':
    main()
