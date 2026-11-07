#!/usr/bin/env python3
"""Run optional sibling consumers against the real composed-input UI."""
import os
import signal
import sys
import tempfile
import time
from rpc import Capture


def main():
    consumer = sys.argv[1]
    assert consumer in ('file', 'obsidian', 'image', 'lsp', 'tex', 'editing')

    def timeout(*_):
        raise TimeoutError(consumer + ' input integration timed out')
    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(30)
    with tempfile.TemporaryDirectory(prefix='input-consumer-', dir='/private/tmp') as directory:
        ui = Capture(dict(os.environ, INPUT_CONSUMER_TMP=directory))

        def lua(code):
            return ui.request('nvim_exec_lua', [code, []])

        def wait(expression):
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                if lua('return ' + expression):
                    return
            raise AssertionError(expression + '\n' + (ui.frames[-1] if ui.frames else 'no frame'))

        def keys(value):
            ui.request('nvim_input', [value])

        def selected(value, column):
            wait("input.get_layout()~=nil and vim.fn.mode()=='s'")
            assert lua('return table.concat(vim.api.nvim_buf_get_lines(0,0,-1,false),"\\n")') == value
            assert lua('return vim.api.nvim_win_get_cursor(0)') == [1, column]
            lua('vim.cmd.redraw()')
            assert value in ui.frames[-1], ui.frames[-1]

        try:
            ui.request('nvim_ui_attach', [120, 36, {'rgb': True, 'ext_linegrid': True}])
            lua("vim.opt.rtp:prepend(vim.fn.getcwd()); parent=vim.fs.dirname(vim.fn.getcwd()); "
                "for _,name in ipairs({'file-tools','obsidian-tools','image-tools','lsp-tools','tex-tools','editing-tools','markdown-tools','motion-tools','selection-tools','git-tools','pairs'}) do vim.opt.rtp:append(parent..'/'..name..'.nvim') end; "
                "input=require('input-tools'); input.setup({window={row=3}}); tmp=vim.env.INPUT_CONSUMER_TMP; "
                "function write(path,lines) vim.fn.mkdir(vim.fs.dirname(path),'p');vim.fn.writefile(lines,path) end; "
                "function source(path,lines,ft) write(path,lines);vim.cmd('edit! '..vim.fn.fnameescape(path));vim.bo.filetype=ft or '';source_buf=vim.api.nvim_get_current_buf();source_win=vim.api.nvim_get_current_win() end")

            if consumer == 'file':
                lua("write(tmp..'/旧名.tex',{'file body'}); files=require('file_tools');files.setup({tree={icons=false}}); "
                    "tree=require('file_tools.tree');state=files.open({root=tmp,focus=true}); "
                    "for row,node in ipairs(state.nodes) do if node.name=='旧名.tex' then vim.api.nvim_win_set_cursor(state.win,{row,0}) end end; "
                    "vim.fn.maparg('r','n',false,true).callback()")
                selected(directory + '/旧名.tex', len((directory + '/').encode()))
                keys('新名<CR>')
                wait("not input.get_window() and vim.uv.fs_stat(tmp..'/新名.tex')~=nil")
                assert lua("return vim.fn.readfile(tmp..'/新名.tex')") == ['file body']
                assert not lua("return vim.uv.fs_stat(tmp..'/旧名.tex')~=nil")
                lua('files.close()')

            elif consumer == 'obsidian':
                lua("vim.fn.mkdir(tmp..'/.obsidian','p');source(tmp..'/notes/旧标题.md',{'# Heading'},'markdown'); "
                    "write(tmp..'/notes/reference.md',{'[[notes/旧标题]]'}); obs=require('obsidian_tools');obs.setup({workspaces={{path=tmp}}});obs.rename()")
                selected('notes/旧标题.md', 6)
                keys('新标题<CR>')
                wait("not input.get_window() and vim.uv.fs_stat(tmp..'/notes/新标题.md')~=nil")
                assert lua("return vim.api.nvim_buf_get_name(source_buf)") == directory + '/notes/新标题.md'
                assert '新标题' in lua("return table.concat(vim.fn.readfile(tmp..'/notes/reference.md'),'\\n')")
                lua('obs.dispose()')

            elif consumer == 'image':
                lua("source(tmp..'/paper.md',{'body'},'markdown'); I=require('image_tools.workflow.insert'); "
                    "fixture=parent..'/image-tools.nvim/tests/fixtures/fixture.png'; "
                    "cancel=I.files({fixture},{filename='figure',prompt_for_file_name=true},function(err,paths) image_err=err;image_paths=paths;image_done=true end)")
                selected('figure.png', 0)
                keys('新图<CR>')
                wait('image_done')
                assert lua('return image_err') is None
                assert lua('return vim.fs.basename(image_paths[1])') == '新图.png'
                assert '新图.png' in lua('return table.concat(vim.api.nvim_buf_get_lines(source_buf,0,-1,false),"\\n")')
                lua("image_done=false; cancel=I.files({fixture,fixture},{filename='next',prompt_for_file_name=true},function(err) image_err=err;image_done=true end)")
                selected('next.png', 0)
                first_window = lua('return input.get_window()')
                keys('first<CR>')
                wait("input.get_window()~=nil and input.get_window()~=" + str(first_window) + " and vim.fn.mode()=='s' and vim.uv.fs_stat(tmp..'/Figures/first.png')~=nil")
                lua('cancel();cancel()')
                wait('image_done and not input.get_window()')
                assert lua('return image_err') == 'Cancelled'
                assert not lua("return vim.uv.fs_stat(tmp..'/Figures/first.png')~=nil")

            elif consumer == 'lsp':
                lua("source(tmp..'/main.lua',{'foo foo'},'lua'); tools=require('lsp-tools'); "
                    "tools.setup({breadcrumbs=false,code_actions=false,references=false}); "
                    "client_id=vim.lsp.start({name='composed-input-test',cmd={'python3',parent..'/lsp-tools.nvim/tests/server.py'},root_dir=tmp})")
                wait('vim.lsp.get_client_by_id(client_id).initialized')
                lua('tools.rename()')
                selected('foo', 0)
                keys('bar<CR>')
                wait("require('lsp-tools.selection').current()~=nil and require('lsp-tools.selection').current():current()~=nil")
                assert lua('return vim.api.nvim_buf_get_lines(source_buf,0,-1,false)') == ['foo foo']
                lua("require('lsp-tools.selection').current():confirm()")
                wait("vim.api.nvim_buf_get_lines(source_buf,0,1,false)[1]=='bar bar'")
                lua('vim.lsp.get_client_by_id(client_id):stop(true)')

            elif consumer == 'tex':
                lua("vim.treesitter.language.add('latex',{path=vim.env.TEX_TOOLS_TEST_PARSER}); "
                    "source(tmp..'/main.tex',{'\\\\begin{equation}','x=1','\\\\end{equation}'},'tex'); "
                    "tex=require('tex-tools');vim.api.nvim_win_set_cursor(0,{2,0});assert(tex.rename_environment())")
                selected('equation', 0)
                keys('align<CR>')
                wait('not input.get_window()')
                wait("vim.api.nvim_buf_get_lines(source_buf,0,1,false)[1]=='\\\\begin{align}'")
                assert lua('return vim.api.nvim_buf_get_lines(source_buf,2,3,false)[1]') == '\\end{align}'
                lua('assert(tex.rename_environment())')
                selected('align', 0)
                lua("vim.notify=function(message) stale_notice=message end;vim.api.nvim_buf_set_lines(source_buf,1,2,false,{'changed'})")
                keys('stale<CR>')
                wait('not input.get_window() and stale_notice~=nil')
                assert lua('return vim.api.nvim_buf_get_lines(source_buf,0,1,false)[1]') == '\\begin{align}'

            else:
                lua("source(tmp..'/align.txt',{'x:1','long:2'}); A=require('editing_tools.align'); "
                    "range={start={0,0},finish={1,6},mode='line'};A.interactive(range); "
                    "vim.fn.maparg('d','n',false,true).callback()")
                selected('=', 0)
                assert lua('return A.is_active()')
                assert lua('return vim.api.nvim_buf_get_lines(source_buf,0,-1,false)') == ['x:1', 'long:2']
                keys(':<CR>')
                wait("not input.get_window() and A.is_active() and vim.api.nvim_get_current_buf()==source_buf")
                assert lua('return vim.api.nvim_buf_get_lines(source_buf,0,-1,false)') == ['x:1', 'long:2']
                keys('<CR>')
                wait('not A.is_active()')
                actual = lua('return vim.api.nvim_buf_get_lines(source_buf,0,-1,false)')
                assert actual == ['x    : 1', 'long : 2'], (actual, lua('return vim.v.errmsg'), ui.frames[-1])
                lua("A.interactive(range);vim.fn.maparg('d','n',false,true).callback()")
                selected('=', 0)
                keys('<C-c>')
                wait('not input.get_window() and A.is_active()')
                keys('<Esc>')
                wait('not A.is_active()')
                lua("A.interactive(range);vim.fn.maparg('d','n',false,true).callback()")
                selected('=', 0)
                lua('A.cancel()')
                wait('not input.get_window() and not A.is_active()')
                assert lua('return vim.api.nvim_get_current_buf()==source_buf')

            assert lua('return input.get_layout()') is None
            print(consumer + ': actual composed input, front cursor, replacement and owner lifecycle passed')
        finally:
            signal.alarm(0)
            ui.close()


if __name__ == '__main__':
    main()
