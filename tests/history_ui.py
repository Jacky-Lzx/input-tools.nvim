#!/usr/bin/env python3
"""Check explicit history keys, draft restoration and multiline editing."""
import os
import signal
import time
from rpc import Capture


def main():
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('history timeout')))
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

    def open(value, group='one', extra=''):
        lua("done=false;h=input.input({vim_mode=true,history='" + group + "',default='" + value + "'" + extra + "},function(v) result=v;done=true end)")
        wait("vim.fn.mode()=='i'")

    def current(text):
        wait('table.concat(vim.api.nvim_buf_get_lines(0,0,-1,false),"\\n")=='+repr(text))

    try:
        ui.request('nvim_ui_attach', [100, 30, {'rgb': True, 'ext_linegrid': True}])
        lua("vim.opt.rtp:prepend(vim.fn.getcwd());input=require('input-tools')")
        for value in ('alpha', 'beta', 'alpha'):
            open(value)
            keys('<CR>')
            wait('done')
        open('draft')
        for key, text in (('<Up>', 'alpha'), ('<Up>', 'beta'), ('<Down>', 'alpha'), ('<Down>', 'draft')):
            keys(key)
            current(text)
        keys('<C-u>cancelled<C-c>')
        wait('done')
        open('other', 'two')
        keys('<Up>')
        current('other')
        keys('<C-c>')
        wait('done')
        open('draft')
        keys('<Up>')
        current('alpha')
        keys('<C-c>')
        wait('done')
        # Enter is an explicit newline only when multiline=true.
        open('', 'multi', ',multiline=true,hints=true')
        keys('first<CR>second')
        current('first\nsecond')
        assert not lua('return done')
        keys('<C-s>')
        wait('done')
        assert lua('return result') == 'first\nsecond'
        open('draft', 'multi', ',multiline=true')
        keys('<C-Up>')
        current('first\nsecond')
        keys('<C-Down>')
        current('draft')
        ui.request('nvim_paste', ['A\nB', True, -1])
        current('draftA\nB')
        keys('<Esc><CR>')
        wait('done')
        assert lua('return result') == 'draftA\nB'
        # A selected multiline default is replaced by a newline, not confirmed.
        lua("done=false;input.input({vim_mode=true,multiline=true,default={{text='old',selected=true}}},function(v) result=v;done=true end)")
        wait("vim.fn.mode()=='s'")
        keys('<CR>X')
        current('\nX')
        keys('<C-s>')
        wait('done')
        assert lua('return result') == '\nX'
        print('history UI: key isolation, deduplication, cancelled drafts, browsing restoration, multiline keys and paste passed')
    finally:
        signal.alarm(0)
        ui.close()


if __name__ == '__main__':
    main()
