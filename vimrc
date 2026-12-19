" ======================================================
" Vim KISS 配置：C / C++23 / Markdown / Termdebug
" 可迁移：Arch Linux、Termux
" 缺少可选依赖时自动降级，用 :VimDoctor 自检
" 仓库：~/.vim
" ======================================================

set nocompatible
filetype plugin indent on
syntax enable

" 工具输出统一英文：gdb / gcc / clangd 的提示更好读
" 当前系统 LANG=zh_CN.UTF-8 会把 gdb 的消息本地化
let $LC_MESSAGES = 'C'

" ---------- 基础显示与体验 ----------
if has('termguicolors')
  set termguicolors
endif

set number
set ruler
set hidden
set nowrap
set signcolumn=auto
set cursorline
set scrolloff=8
set sidescrolloff=8
set updatetime=300
set timeoutlen=500
set completeopt=menuone,noinsert,noselect
set pumheight=15
set shortmess+=c
set ignorecase
set smartcase
set incsearch
set hlsearch
set mouse=a
set nobackup
set nowritebackup
set noswapfile
set autoread
set splitbelow
set splitright
set wildmode=longest:full,full
set wildmenu
set laststatus=2
set title
set showmatch
set backspace=indent,eol,start
" 块选择时允许光标越过行尾，Ctrl-V 处理长短不齐的行更方便
set virtualedit=block

" 撤销文件目录（没有 +persistent_undo 时自动跳过）
if has('persistent_undo')
  set undofile
  if !isdirectory(expand('~/.vim/undo'))
    call mkdir(expand('~/.vim/undo'), 'p')
  endif
  set undodir=~/.vim/undo
endif

" 中文编码兼容
set fileencoding=utf-8
set fileencodings=utf-8,gb18030,gbk,big5,latin1

" ---------- 缩进 ----------
set expandtab
set tabstop=4
set shiftwidth=4
set softtabstop=4
set autoindent
set smartindent

" Markdown 标题折叠（Vim 自带 markdown ftplugin 的功能）
let g:markdown_folding = 1

augroup vim_kiss
  autocmd!
  autocmd FileType make setlocal noexpandtab
  autocmd FileType c,cpp setlocal colorcolumn=80
  autocmd FileType markdown setlocal wrap linebreak
        \ conceallevel=2 concealcursor=nc foldlevel=99
  " 题面只读，避免误修改；确实要改用 :setlocal modifiable
  autocmd BufRead,BufNewFile */problem.md setlocal readonly nomodifiable
  " 打开文件时恢复上次光标位置
  autocmd BufReadPost *
        \ if line("'\"") >= 1 && line("'\"") <= line("$") |
        \   exe "normal! g`\"" |
        \ endif
augroup END

let mapleader = ' '

" ---------- 配色（配色缺失时保持默认，不报错） ----------
if filereadable(expand('~/.vim/colors/darklavender.vim'))
  colorscheme darklavender
endif

" ---------- 插件（没有 vim-plug 也能用基础功能） ----------
let s:has_plug = filereadable(expand('~/.vim/autoload/plug.vim'))
if s:has_plug
  call plug#begin('~/.vim/plugged')
  Plug 'neoclide/coc.nvim', {'branch': 'release'}
  Plug 'octol/vim-cpp-enhanced-highlight'
  call plug#end()
endif

" ---------- coc.nvim（没有 node/coc 时自动降级为普通 Vim） ----------
let s:has_coc = s:has_plug
      \ && isdirectory(expand('~/.vim/plugged/coc.nvim'))
      \ && executable('node')

if s:has_coc
  let g:coc_global_extensions = ['coc-clangd', 'coc-pyright']

  function! CheckBackspace() abort
    let col = col('.') - 1
    return !col || getline('.')[col - 1] =~# '\s'
  endfunction

  inoremap <silent><expr> <TAB>
        \ coc#pum#visible() ? coc#pum#next(1) :
        \ CheckBackspace() ? "\<Tab>" :
        \ coc#refresh()
  inoremap <expr><S-TAB> coc#pum#visible() ? coc#pum#prev(1) : "\<C-h>"
  inoremap <silent><expr> <CR> coc#pum#visible() ? coc#pum#confirm() : "\<C-g>u\<CR>"
  inoremap <silent><expr> <C-Space> coc#refresh()

  " LSP 跳转 / 重构 / 诊断
  nmap <silent> gd <Plug>(coc-definition)
  nmap <silent> gy <Plug>(coc-type-definition)
  nmap <silent> gi <Plug>(coc-implementation)
  nmap <silent> gr <Plug>(coc-references)
  nmap <silent> <leader>rn <Plug>(coc-rename)
  nmap <silent> <leader>ac <Plug>(coc-codeaction)
  nmap <silent> [g <Plug>(coc-diagnostic-prev)
  nmap <silent> ]g <Plug>(coc-diagnostic-next)

  " 重启 clangd（.clangd / compile_commands.json 改动后使用）
  nnoremap <silent> <leader>cr :CocRestart<CR>
  " 切换内联提示（inlay hints）
  nnoremap <silent> <leader>H :CocCommand document.toggleInlayHint<CR>
endif

" ---------- 文件查找 / 缓冲区 / 搜索 ----------
set path+=.,src/**,include/**,modules/**
nnoremap <leader>ff :find<Space>
nnoremap <silent> <leader>bl :ls<CR>
nnoremap <silent> <leader>bn :bnext<CR>
nnoremap <silent> <leader>bp :bprevious<CR>
nnoremap <silent> <leader>bd :bdelete<CR>

" 搜索光标下的单词进 quickfix（C / C++ 全项目）
nnoremap <leader>/ :vimgrep /<C-r><C-w>/ **/*.c **/*.h **/*.cpp **/*.cc **/*.cxx **/*.hpp **/*.cppm<CR>:copen<CR>
nnoremap <silent> ]q :cnext<CR>
nnoremap <silent> [q :cprevious<CR>

" ---------- 常用编辑优化 ----------
nnoremap <silent> <leader>w :update<CR>
nnoremap <silent> <leader>h :nohlsearch<CR>

" 窗口切换（Normal 模式单键 Ctrl-h/j/k/l）
nnoremap <silent> <C-h> <C-w>h
nnoremap <silent> <C-j> <C-w>j
nnoremap <silent> <C-k> <C-w>k
nnoremap <silent> <C-l> <C-w>l

" ---------- 68 键：临时标记不碰反引号 ----------
" mm 设置标记 m；Space j 跳回；多个命名标记仍用 ma / 'a / `a
nnoremap <silent> <leader>J mm
nnoremap <silent> <leader>j :silent! execute "normal! `m"<CR>

" ---------- 文件浏览 (netrw) ----------
let g:netrw_banner = 0
let g:netrw_liststyle = 3
nnoremap <silent> <leader>e :Lexplore<CR>

" ---------- 配合 vim-cpp-enhanced-highlight：六色相分离 ----------
highlight Function     guifg=#84b6f4 guibg=NONE gui=NONE ctermfg=111 ctermbg=NONE cterm=NONE
highlight link cFunction      Function
highlight link cppFunction    Function
highlight link cppMethod      Function

highlight Type         guifg=#e6c186 guibg=NONE gui=NONE ctermfg=180 ctermbg=NONE cterm=NONE
highlight Structure    guifg=#e6c186 guibg=NONE gui=NONE ctermfg=180 ctermbg=NONE cterm=NONE
highlight StorageClass guifg=#e6c186 guibg=NONE gui=NONE ctermfg=180 ctermbg=NONE cterm=NONE
highlight Typedef      guifg=#e6c186 guibg=NONE gui=NONE ctermfg=180 ctermbg=NONE cterm=NONE
highlight link cType          Type
highlight link cppType        Type
highlight link cppEnum        Type
highlight link cCustomClass   Type
highlight link cppCustomClass Type

highlight Macro        guifg=#f2a483 guibg=NONE gui=NONE ctermfg=209 ctermbg=NONE cterm=NONE
highlight PreProc      guifg=#f2a483 guibg=NONE gui=NONE ctermfg=209 ctermbg=NONE cterm=NONE
highlight Include      guifg=#f2a483 guibg=NONE gui=NONE ctermfg=209 ctermbg=NONE cterm=NONE
highlight Define       guifg=#f2a483 guibg=NONE gui=NONE ctermfg=209 ctermbg=NONE cterm=NONE

highlight Member       guifg=#7fd8c8 guibg=NONE gui=NONE ctermfg=116 ctermbg=NONE cterm=NONE
highlight link cMember        Member
highlight link cppMember      Member

" ======================================================
" ---------- Makefile + GDB KISS 工作流 ----------
" ======================================================

if executable('make')
  set makeprg=make
endif

" 编译：失败且有错误时自动打开 quickfix
function! s:Make() abort
  if !executable('make')
    echohl ErrorMsg
    echom '缺少 make。Arch: sudo pacman -S make | Termux: pkg install make'
    echohl None
    return
  endif
  make
  if v:shell_error != 0 && !empty(getqflist())
    copen
  endif
endfunction

nnoremap <silent> <leader>m :call <SID>Make()<CR>

" 运行 / 清理 / 生成 compdb（缺少 make 时给出明确提示）
function! s:Run() abort
  if !executable('make')
    echohl ErrorMsg
    echom '缺少 make。Arch: sudo pacman -S make | Termux: pkg install make'
    echohl None
    return
  endif
  term make run
endfunction
nnoremap <silent> <leader>r :call <SID>Run()<CR>
nnoremap <silent> <leader>mc :!make clean<CR>
nnoremap <silent> <leader>mg :!make compdb<CR>

" Quickfix 窗口开关
nnoremap <silent> <leader>co :copen<CR>
nnoremap <silent> <leader>cc :cclose<CR>

" ---------- 调试：termdebug + gdb ----------
" 前置条件：Makefile 用 Debug/-g 构建，否则 gdb 报
"   No symbol table is loaded. Use the "file" command.
silent! packadd termdebug
if exists(':Termdebug')
  let g:termdebug_config = {'wide': 1, 'termdebugger': 'gdb'}
endif

" 启动调试前把缺失依赖说清楚
function! s:StartDebug(prog) abort
  if !exists(':Termdebug')
    echohl ErrorMsg
    echom 'Termdebug 不可用：需要 Vim 9 +terminal'; echom 'Arch 用 vim 包；Termux 用 pkg install vim'
    echohl None
    return
  endif
  if !executable('gdb')
    echohl ErrorMsg
    echom '缺少 gdb。Arch: sudo pacman -S gdb | Termux: pkg install gdb'
    echohl None
    return
  endif
  if !filereadable(a:prog)
    echohl ErrorMsg
    echom '找不到 ' . a:prog . '，先按 Space m 编译'
    echohl None
    return
  endif
  execute 'Termdebug ' . fnameescape(a:prog)
endfunction

" GDB 调试快捷键（全部 2 键；F 键为 1 键备用）
" 未启动 Termdebug 时静默忽略，避免 E492
" Space d: 编译 + 调试
nnoremap <silent> <leader>d  :call <SID>MakeAndDebug()<CR>
" Space D: 不编译，直接调试
nnoremap <silent> <leader>D  :call <SID>StartDebug('./build/app')<CR>
" Space p: 断点 (point)
nnoremap <silent> <leader>p  :silent! Break<CR>
" Space g: 继续 (go)
nnoremap <silent> <leader>g  :silent! Continue<CR>
" Space n: 单步跳过
nnoremap <silent> <leader>n  :silent! Next<CR>
" Space i: 单步进入 (into)
nnoremap <silent> <leader>i  :silent! Step<CR>
" Space o: 跳出 (out)
nnoremap <silent> <leader>o  :silent! Finish<CR>
" Space s: 停止
nnoremap <silent> <leader>s  :silent! Stop<CR>
" Space v: 查看变量 (view)
nnoremap <silent> <leader>v  :silent! Evaluate<CR>

" 备用 F 键映射（1 键，F8 为断点开关）
nnoremap <F8>   :silent! ToggleBreak<CR>
nnoremap <F9>   :silent! Break<CR>
nnoremap <F5>   :silent! Continue<CR>
nnoremap <F10>  :silent! Next<CR>
nnoremap <F11>  :silent! Step<CR>
nnoremap <F12>  :silent! Finish<CR>
nnoremap <S-F5> :silent! Stop<CR>

" 一键编译并调试（编译成功才启动 GDB）
function! s:MakeAndDebug() abort
  if !executable('make')
    echohl ErrorMsg
    echom '缺少 make。Arch: sudo pacman -S make | Termux: pkg install make'
    echohl None
    return
  endif
  make
  if v:shell_error != 0
    if !empty(getqflist())
      copen
    endif
    echohl ErrorMsg
    echom '❌ 编译失败，请先修复错误！'
    echohl None
    return
  endif
  call s:StartDebug('./build/app')
endfunction

" ======================================================
" ---------- Python：运行 / pdb / ruff ----------
" ======================================================
function! s:PyExe() abort
  for l:p in [getcwd() . '/.venv/bin/python', expand('%:p:h') . '/.venv/bin/python']
    if executable(l:p)
      return l:p
    endif
  endfor
  if executable('python3')
    return 'python3'
  elseif executable('python')
    return 'python'
  endif
  return ''
endfunction

function! s:PyRun() abort
  let l:py = s:PyExe()
  if empty(l:py)
    echohl ErrorMsg
    echom '找不到 python3。Arch: pacman -S python | Termux: pkg install python'
    echohl None
    return
  endif
  silent write
  execute 'term ++shell ' . shellescape(l:py) . ' ' . shellescape(expand('%:p'))
endfunction

function! s:PyDebug() abort
  let l:py = s:PyExe()
  if empty(l:py)
    echohl ErrorMsg
    echom '找不到 python3。Arch: pacman -S python | Termux: pkg install python'
    echohl None
    return
  endif
  silent write
  execute 'term ++shell ' . shellescape(l:py) . ' -m pdb ' . shellescape(expand('%:p'))
endfunction

function! s:PyRuff() abort
  if executable('ruff')
    return 'ruff'
  elseif executable('uvx')
    return 'uvx ruff'
  endif
  return ''
endfunction

function! s:PyFormat() abort
  let l:ruff = s:PyRuff()
  if empty(l:ruff)
    echohl ErrorMsg
    echom '需要 ruff：uv tool install ruff（或安装 uvx）'
    echohl None
    return
  endif
  silent write
  let l:out = system(l:ruff . ' format ' . shellescape(expand('%:p')) . ' 2>&1')
  if v:shell_error != 0
    echohl ErrorMsg
    echom l:out
    echohl None
    return
  endif
  silent edit!
  echo '✔ ruff format'
endfunction

function! s:PyLint() abort
  let l:ruff = s:PyRuff()
  if empty(l:ruff)
    echohl ErrorMsg
    echom '需要 ruff：uv tool install ruff（或安装 uvx）'
    echohl None
    return
  endif
  silent write
  let l:out = system(l:ruff . ' check --quiet --output-format concise ' . shellescape(expand('%:p')) . ' 2>&1')
  if v:shell_error != 0
    cexpr l:out
    copen
  else
    cexpr ''
    silent! cclose
    echo '✔ ruff check: clean'
  endif
endfunction

function! s:PojSubmit() abort
  let l:launcher = expand('~/.vim/shell/poj')
  if !executable(l:launcher)
    let l:launcher = expand('~/.vim/shell/poj.py')
  endif
  if !filereadable(l:launcher) && !executable(l:launcher)
    echohl ErrorMsg
    echom '找不到 poj.py：' . l:launcher
    echohl None
    return
  endif
  execute '! ' . shellescape(l:launcher) . ' submit ' . shellescape(expand('%:p'))
endfunction

function! s:SetupPython() abort
  " Python 文件里覆盖全局的 C/C++ 运行/调试键
  nnoremap <buffer> <silent> <leader>r :call <SID>PyRun()<CR>
  nnoremap <buffer> <silent> <leader>d :call <SID>PyDebug()<CR>
  nnoremap <buffer> <silent> <leader>F :call <SID>PyFormat()<CR>
  nnoremap <buffer> <silent> <leader>l :call <SID>PyLint()<CR>
  nnoremap <buffer> <silent> <leader>u :call <SID>PojSubmit()<CR>
endfunction

augroup vim_kiss_python
  autocmd!
  autocmd FileType python call s:SetupPython()
augroup END

" ---------- Markdown：语法、折叠、渲染预览、图片 ----------
function! s:MdPreviewConceal() abort
  let l:src = win_getid()
  execute 'vertical rightbelow split ' . fnameescape(expand('%:p'))
  setlocal wrap linebreak conceallevel=2 concealcursor=nc
  setlocal foldlevel=99 nonumber signcolumn=no
  setlocal scrollbind
  call win_gotoid(l:src)
  setlocal wrap linebreak conceallevel=0 concealcursor=nc
  setlocal scrollbind
  wincmd p
endfunction

function! s:HasPandocAnsi() abort
  if !executable('pandoc')
    return 0
  endif
  return system('pandoc --list-output-formats 2>/dev/null') =~# '\<ansi\>'
endfunction

function! s:MdPreview() abort
  if &filetype !=# 'markdown'
    echohl WarningMsg
    echom 'MdPreview: 当前不是 markdown 文件'
    echohl None
    return
  endif
  if s:HasPandocAnsi()
    " 用已经装好的 pandoc 渲染成 ANSI，在右侧 terminal 里看
    let l:cmd = 'pandoc -f gfm -t ansi --wrap=none ' . shellescape(expand('%:p'))
    execute 'vertical rightbelow new'
    execute 'term ++curwin ++shell ' . l:cmd
    return
  endif
  " 没 pandoc 时退回原来的 conceal 分屏
  call s:MdPreviewConceal()
endfunction
command! MdPreview call <SID>MdPreview()
nnoremap <silent> <leader>mp :MdPreview<CR>

function! s:MdImage() abort
  let l:url = ''
  let l:line = getline('.')
  let l:m = matchlist(l:line, '!\[[^\]]*\](\([^)]\+\))')
  if !empty(l:m)
    let l:url = trim(l:m[1])
  endif
  if empty(l:url)
    let l:all = join(getline(1, '$'), "\n")
    let l:m = matchlist(l:all, '!\[[^\]]*\](\([^)]\+\))')
    if !empty(l:m)
      let l:url = trim(l:m[1])
    endif
  endif
  if empty(l:url)
    echohl WarningMsg
    echom 'MdImage: 当前文件里没有 Markdown 图片'
    echohl None
    return
  endif
  if l:url =~# '^/'
    let l:url = 'https://python.xidian.edu.cn' . l:url
  endif

  let l:cache = expand('~/.cache/vim-md')
  call mkdir(l:cache, 'p')
  let l:name = fnamemodify(split(l:url, '?')[0], ':t')
  if empty(l:name)
    let l:name = 'image.png'
  endif
  let l:path = l:cache . '/' . l:name
  call system('curl -fsSL ' . shellescape(l:url) . ' -o ' . shellescape(l:path) . ' 2>/dev/null')
  if v:shell_error != 0 || !filereadable(l:path)
    echohl ErrorMsg
    echom 'MdImage: 下载图片失败: ' . l:url
    echohl None
    return
  endif

  let l:opener = ''
  for l:cmd in ['imv', 'xdg-open', 'termux-open']
    if executable(l:cmd)
      let l:opener = l:cmd
      break
    endif
  endfor
  if !empty(l:opener)
    call system(l:opener . ' ' . shellescape(l:path) . ' >/dev/null 2>&1 &')
    echom '图片已打开: ' . l:path
  elseif executable('kitty')
    execute '!kitty +kitten icat ' . shellescape(l:path)
  else
    echom '图片已保存: ' . l:path
  endif
endfunction
command! MdImage call <SID>MdImage()
nnoremap <silent> <leader>mi :MdImage<CR>

" ======================================================
" ---------- man.vim ----------
" ======================================================
if filereadable($VIMRUNTIME . '/ftplugin/man.vim')
  runtime! ftplugin/man.vim
endif

augroup vim_kiss_man
  autocmd!
  autocmd FileType c,cpp
        \ if exists(':Man') && executable('man') |
        \   nnoremap <buffer> <silent> K :vertical Man 3 <C-R>=expand("<cword>")<CR><CR> |
        \ endif
augroup END

" ---------- 精准剪贴板策略 (KISS) ----------
" clipboard 未设 unnamedplus，d/dd 默认进 Vim 内部寄存器，不污染系统剪贴板
" 只有主动按下 y 系列命令时，才写入系统剪贴板 "+"
nnoremap <silent> y "+y
xnoremap <silent> y "+y
nnoremap <silent> yy "+yy

" 修正 Y 映射：复制到行尾并写入系统剪贴板
nnoremap <silent> Y "+y$

" ===== 禁用方向键 =====
noremap <Up> <Nop>
noremap <Down> <Nop>
noremap <Left> <Nop>
noremap <Right> <Nop>
inoremap <Up> <Nop>
inoremap <Down> <Nop>
inoremap <Left> <Nop>
inoremap <Right> <Nop>

" ---------- SSH / 无剪贴板环境回退 ----------
if !(has('clipboard') && (has('gui_running') || !empty($DISPLAY) || !empty($WAYLAND_DISPLAY)))
  nnoremap y y
  xnoremap y y
  nnoremap yy yy
  nnoremap Y y$
endif

" >>> switch-pair (python3) >>>
if has('python3') && filereadable(expand('~/.vim/switch_pair.py'))
  py3file ~/.vim/switch_pair.py
  nnoremap <silent> <leader>a :py3 switch()<CR>
endif
" <<< switch-pair <<<

" ======================================================
" ---------- 环境自检 ----------
" ======================================================
function! s:Dep(name, hint) abort
  if executable(a:name)
    return '✔ ' . a:name
  endif
  return '✘ ' . a:name . '  → ' . a:hint
endfunction

function! s:VimDoctor() abort
  let l:lines = []
  call add(l:lines, '# Vim 环境自检')
  call add(l:lines, '')
  call add(l:lines, '## Vim')
  call add(l:lines, '- 版本: ' . v:version)
  call add(l:lines, '- +terminal=' . has('terminal')
        \ . ' +clipboard=' . has('clipboard')
        \ . ' +python3=' . has('python3'))
  call add(l:lines, '- +conceal=' . has('conceal')
        \ . ' +folding=' . has('folding')
        \ . ' +persistent_undo=' . has('persistent_undo'))
  call add(l:lines, '- vim-plug: ' . (s:has_plug ? '✔' : '✘ 缺少 ~/.vim/autoload/plug.vim'))
  call add(l:lines, '- coc.nvim: ' . (s:has_coc ? '✔' : '✘ 未安装或缺少 node'))
  call add(l:lines, '')
  call add(l:lines, '## 外部命令')
  call add(l:lines, '- ' . s:Dep('node', 'coc.nvim；Arch: pacman -S nodejs npm | Termux: pkg install nodejs'))
  call add(l:lines, '- ' . s:Dep('clangd', 'LSP；Arch: pacman -S clang | Termux: pkg install clang'))
  call add(l:lines, '- ' . s:Dep('gdb', '调试；Arch: pacman -S gdb | Termux: pkg install gdb'))
  call add(l:lines, '- ' . s:Dep('make', '编译；Arch: pacman -S make | Termux: pkg install make'))
  call add(l:lines, '- ' . s:Dep('gcc', 'C；Termux 通常用 clang 代替'))
  call add(l:lines, '- ' . s:Dep('clang++', 'C++；Arch: pacman -S clang | Termux: pkg install clang'))
  call add(l:lines, '- ' . s:Dep('cmake', 'newcpp；Arch: pacman -S cmake | Termux: pkg install cmake'))
  call add(l:lines, '- ' . s:Dep('ninja', 'newcpp；Arch: pacman -S ninja | Termux: pkg install ninja'))
  call add(l:lines, '- ' . s:Dep('bear', 'newc 的 compdb（可选）'))
  call add(l:lines, '- ' . s:Dep('python3', 'Python 运行；Arch: pacman -S python | Termux: pkg install python'))
  call add(l:lines, '- ' . s:Dep('uv', 'Python 项目管理；Arch: pacman -S uv | Termux: pkg install uv'))
  call add(l:lines, '- ' . s:Dep('ruff', 'Python 格式化/lint；uv tool install ruff'))
  call add(l:lines, '- ' . s:Dep('chafa', '终端验证码回退（可选）'))
  call add(l:lines, '- ' . s:Dep('img2txt', '终端图片回退（可选）'))
  call add(l:lines, '- ' . s:Dep('imv', '图形验证码查看（可选）'))
  call add(l:lines, '- ' . s:Dep('man', 'K 查 man 手册（可选）'))
  call add(l:lines, '')
  call add(l:lines, '## 安装提示')
  call add(l:lines, 'Arch:')
  call add(l:lines, '  sudo pacman -S --needed vim git nodejs npm clang clang-tools gdb make cmake ninja bear python')
  call add(l:lines, 'Termux:')
  call add(l:lines, '  pkg install vim git nodejs clang clang-tools gdb make cmake ninja python')
  call add(l:lines, '  Termux 没有 gcc 时，C 模板会自动改用 clang。')
  call add(l:lines, '')
  call add(l:lines, '## 配置路径')
  call add(l:lines, '- vimrc: ' . expand('~/.vim/vimrc'))
  call add(l:lines, '- coc-settings: ' . expand('~/.vim/coc-settings.json'))
  call add(l:lines, '- C 模板: ' . expand('~/.config/c-template'))
  call add(l:lines, '- C++ 模板: ' . expand('~/.config/cpp-template'))
  call add(l:lines, '- poj.py: ' . (filereadable(expand('~/.vim/shell/poj.py')) ? '✔' : '✘'))

  new
  setlocal buftype=nofile bufhidden=wipe noswapfile
  setlocal filetype=markdown
  call setline(1, l:lines)
  setlocal nomodifiable
endfunction
command! VimDoctor call <SID>VimDoctor()

" ======================================================
" ---------- fcitx5：Visual 模式自动切英文 ----------
" ======================================================
function! s:ImeSetEnglish() abort
  " 1. Rime 自己的 abc/中文 模式（最可靠，对应左 Shift 切换的 abc/雾）
  if executable('busctl')
    call system('busctl --user call org.fcitx.Fcitx5 /rime org.fcitx.Fcitx.Rime1 SetAsciiMode b true 2>/dev/null')
    if v:shell_error == 0
      return
    endif
  endif
  " 2. 普通 fcitx5 输入法回退
  if executable('fcitx5-remote')
    call system('fcitx5-remote -c 2>/dev/null')
  endif
endfunction

function! s:ImeOnModeChanged() abort
  " Visual 模式一律英文
  if mode() =~# '^[vV\x16]'
    call s:ImeSetEnglish()
  endif
endfunction

function! s:ImeOnInsertLeave() abort
  " 离开 Insert 回 Normal/Visual 时也切英文
  call s:ImeSetEnglish()
endfunction

augroup vim_kiss_ime
  autocmd!
  autocmd ModeChanged *:* call s:ImeOnModeChanged()
  autocmd InsertLeave * call s:ImeOnInsertLeave()
augroup END
