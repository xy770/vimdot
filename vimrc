" ======================================================
" Arch Linux Vim C 语言轻量开发环境（KISS 优化版）
" 兼容 Makefile + GDB + coc.nvim
" ======================================================

set nocompatible
filetype plugin indent on
syntax enable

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
set undofile
set autoread
set splitbelow
set splitright
set wildmode=longest:full,full
set wildmenu
set laststatus=2
set title
set showmatch
set backspace=indent,eol,start

" 撤销文件目录
if !isdirectory(expand('~/.vim/undo'))
  call mkdir(expand('~/.vim/undo'), 'p')
endif
set undodir=~/.vim/undo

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

autocmd FileType make setlocal noexpandtab
autocmd FileType c,cpp setlocal colorcolumn=80

" 打开文件时恢复上次光标位置
autocmd BufReadPost *
      \ if line("'\"") >= 1 && line("'\"") <= line("$") |
      \   exe "normal! g`\"" |
      \ endif

let mapleader = ' '

" ---------- 配色 ----------
colorscheme darklavender

" ---------- 插件 ----------
call plug#begin('~/.vim/plugged')
Plug 'neoclide/coc.nvim', {'branch': 'release'}
Plug 'octol/vim-cpp-enhanced-highlight'
call plug#end()

" ---------- coc.nvim ----------
let g:coc_global_extensions = ['coc-clangd']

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

" ---------- 文件查找 / 缓冲区 / 搜索 ----------
set path+=.,src/**,include/**
nnoremap <leader>ff :find<Space>
nnoremap <silent> <leader>bl :ls<CR>
nnoremap <silent> <leader>bn :bnext<CR>
nnoremap <silent> <leader>bp :bprevious<CR>
nnoremap <silent> <leader>bd :bdelete<CR>

" 搜索光标下的单词进 quickfix
nnoremap <leader>g :vimgrep /<C-r><C-w>/ **/*.c **/*.h<CR>:copen<CR>
nnoremap <silent> ]q :cnext<CR>
nnoremap <silent> [q :cprevious<CR>

" ---------- 常用编辑优化 ----------
nnoremap <silent> <leader>w :update<CR>
nnoremap <silent> <leader>h :nohlsearch<CR>

" 窗口切换（Ctrl-h/j/k/l）
nnoremap <silent> <C-h> <C-w>h
nnoremap <silent> <C-j> <C-w>j
nnoremap <silent> <C-k> <C-w>k
nnoremap <silent> <C-l> <C-w>l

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

" ---------- .h <-> .c 切换 ----------
function! s:SwitchHeaderSource() abort
  let l:cur  = expand('%:p')
  let l:name = expand('%:t:r')
  let l:ext  = expand('%:e')
  let l:root = getcwd()

  if l:ext =~# '^c\%(pp\|c\)\?$'
    let l:list = [
          \ l:root . '/include/' . l:name . '.h',
          \ l:root . '/include/' . l:name . '.hpp',
          \ substitute(l:cur, '\.\w\+$', '.h', ''),
          \ ]
  elseif l:ext =~# '^h\%(pp\|h\)\?$'
    let l:list = [
          \ l:root . '/src/' . l:name . '.c',
          \ l:root . '/src/' . l:name . '.cpp',
          \ l:root . '/src/' . l:name . '.cc',
          \ substitute(l:cur, '\.\w\+$', '.c', ''),
          \ ]
  else
    echo 'unsupported: ' . l:ext
    return
  endif

  for l:f in l:list
    if filereadable(l:f)
      execute 'edit ' . fnameescape(l:f)
      return
    endif
  endfor
  echo 'no pair: ' . l:cur
endfunction
nnoremap <leader>a :call <SID>SwitchHeaderSource()<CR>

" ---------- K 键查看 man 手册 (修复 E492) ----------
" 不再使用 :Man 命令，直接调用系统底层 man 3

" ======================================================
" ---------- Makefile + GDB KISS 工作流 ----------
" ======================================================

" 绑定 make 命令
set makeprg=make

" 编译：失败且有错误时自动打开 quickfix
function! s:Make() abort
  make
  if v:shell_error != 0 && !empty(getqflist())
    copen
  endif
endfunction

" 编译、运行、清理、生成 compdb
nnoremap <silent> <leader>m :call <SID>Make()<CR>
nnoremap <silent> <leader>r :term make run<CR>
nnoremap <silent> <leader>mc :!make clean<CR>
nnoremap <silent> <leader>mg :!make compdb<CR>

" Quickfix 窗口开关
nnoremap <silent> <leader>co :copen<CR>
nnoremap <silent> <leader>cc :cclose<CR>

" ---------- 调试：termdebug + gdb ----------
silent! packadd termdebug
let g:termdebug_config = {'wide': 1, 'termdebugger': 'gdb'}

" GDB 调试快捷键
nnoremap <silent> <leader>db :Break<CR>       " 断点
nnoremap <silent> <leader>dc :Continue<CR>    " 继续
nnoremap <silent> <leader>do :Next<CR>        " 单步跳过（termdebug 命令为 :Next）
nnoremap <silent> <leader>di :Step<CR>        " 单步进入
nnoremap <silent> <leader>df :Finish<CR>      " 跳出函数
nnoremap <silent> <leader>ds :Stop<CR>        " 停止调试
nnoremap <silent> <leader>de :Evaluate<CR>    " 查看变量

" 备用 F 键映射
nnoremap <F9>   :silent! Break<CR>
nnoremap <F5>   :silent! Continue<CR>
nnoremap <F10>  :silent! Next<CR>
nnoremap <F11>  :silent! Step<CR>
nnoremap <F12>  :silent! Finish<CR>
nnoremap <S-F5> :silent! Stop<CR>

" 一键编译并调试（编译成功才启动 GDB）
function! s:MakeAndDebug() abort
  make
  if v:shell_error != 0
    if !empty(getqflist())
      copen
    endif
    echo "❌ 编译失败，请先修复错误！"
    return
  endif
  if exists(':Termdebug')
    Termdebug ./build/app
  else
    echo "termdebug 未加载（检查 packadd）"
  endif
endfunction
nnoremap <silent> <leader>dd :call <SID>MakeAndDebug()<CR>

" 确保加载 Vim 内置的 man.vim 插件
runtime! ftplugin/man.vim

" 按 K 键，在垂直分屏中打开 man 3 手册
autocmd FileType c,cpp nnoremap <buffer> <silent> K :vertical Man 3 <C-R>=expand("<cword>")<CR><CR>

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
