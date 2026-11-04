" ======================================================
" darklavender.vim
" 深色 + 淡紫氛围配色（传统 Vim 8/9 兼容，无需插件）
" 主色：背景 #15121d  淡紫 #c4b5fd  紫 #a78bfa  注释 #6e6889
" ======================================================

hi clear
if exists('syntax_on')
  syntax reset
endif
let g:colors_name = 'darklavender'

" ---------- 基础 ----------
hi Normal        guifg=#d8d3ea guibg=NONE    gui=NONE ctermfg=NONE ctermbg=233 cterm=NONE
hi NonText       guifg=#4a4462 guibg=NONE    gui=NONE ctermfg=240 ctermbg=NONE cterm=NONE
hi EndOfBuffer   guifg=#4a4462 guibg=NONE    gui=NONE ctermfg=240 ctermbg=NONE cterm=NONE
hi SpecialKey    guifg=#4a4462 guibg=NONE    gui=NONE ctermfg=240 ctermbg=NONE cterm=NONE
hi Conceal       guifg=#6e6889 guibg=NONE    gui=NONE ctermfg=244 ctermbg=NONE cterm=NONE
hi Directory     guifg=#b4a0f0 guibg=NONE    gui=bold ctermfg=177 ctermbg=NONE cterm=bold

" ---------- 行号 / 符号列 / 光标 ----------
hi LineNr        guifg=#55506e guibg=NONE    gui=NONE ctermfg=240 ctermbg=NONE cterm=NONE
hi CursorLineNr  guifg=#c4b5fd guibg=NONE    gui=bold ctermfg=183 ctermbg=NONE cterm=bold
hi SignColumn    guifg=NONE    guibg=#15121d gui=NONE ctermfg=NONE ctermbg=233 cterm=NONE
hi ColorColumn   guifg=NONE    guibg=#1c1826 gui=NONE ctermfg=NONE ctermbg=234 cterm=NONE
hi CursorLine    guifg=NONE    guibg=#201b2d gui=NONE ctermfg=NONE ctermbg=235 cterm=NONE
hi CursorColumn  guifg=NONE    guibg=#201b2d gui=NONE ctermfg=NONE ctermbg=235 cterm=NONE
hi Cursor        guifg=#15121d guibg=#c4b5fd gui=NONE ctermfg=233 ctermbg=183 cterm=NONE

" ---------- 搜索 / 选区 / 匹配 ----------
hi Search        guifg=#efeaff guibg=#4a3b6b gui=NONE ctermfg=255 ctermbg=61 cterm=NONE
hi IncSearch     guifg=#15121d guibg=#c4b5fd gui=bold ctermfg=233 ctermbg=183 cterm=bold
hi MatchParen    guifg=#efeaff guibg=#4a3b6b gui=bold ctermfg=255 ctermbg=61 cterm=bold
hi Visual        guifg=NONE    guibg=#332a4a gui=NONE ctermfg=NONE ctermbg=60 cterm=NONE
hi VisualNOS     guifg=NONE    guibg=#332a4a gui=NONE ctermfg=NONE ctermbg=60 cterm=NONE

" ---------- 弹窗 / 状态栏 / 分割线 ----------
hi Pmenu         guifg=#c9c3dd guibg=#1d1927 gui=NONE ctermfg=251 ctermbg=234 cterm=NONE
hi PmenuSel      guifg=#efeaff guibg=#3f3560 gui=NONE ctermfg=255 ctermbg=61 cterm=NONE
hi PmenuSbar     guifg=NONE    guibg=#241f33 gui=NONE ctermfg=NONE ctermbg=234 cterm=NONE
hi PmenuThumb    guifg=NONE    guibg=#4a4462 gui=NONE ctermfg=NONE ctermbg=240 cterm=NONE
hi WildMenu      guifg=#efeaff guibg=#3f3560 gui=NONE ctermfg=255 ctermbg=61 cterm=NONE
hi StatusLine    guifg=#c9b8f0 guibg=#241f33 gui=bold ctermfg=183 ctermbg=235 cterm=bold
hi StatusLineNC  guifg=#6e6889 guibg=#1d1927 gui=NONE ctermfg=244 ctermbg=234 cterm=NONE
hi VertSplit     guifg=#2a2438 guibg=NONE    gui=NONE ctermfg=238 ctermbg=NONE cterm=NONE
hi TabLine       guifg=#6e6889 guibg=#1d1927 gui=NONE ctermfg=244 ctermbg=234 cterm=NONE
hi TabLineSel    guifg=#c4b5fd guibg=#241f33 gui=bold ctermfg=183 ctermbg=235 cterm=bold
hi TabLineFill   guifg=NONE    guibg=#1d1927 gui=NONE ctermfg=NONE ctermbg=234 cterm=NONE
hi Folded        guifg=#6e6889 guibg=#1d1927 gui=NONE ctermfg=244 ctermbg=234 cterm=NONE

" ---------- 消息 ----------
hi ErrorMsg      guifg=#f28b9b guibg=NONE gui=bold ctermfg=203 ctermbg=NONE cterm=bold
hi WarningMsg    guifg=#f5d78e guibg=NONE gui=bold ctermfg=222 ctermbg=NONE cterm=bold
hi MoreMsg       guifg=#a3d9c0 guibg=NONE gui=bold ctermfg=150 ctermbg=NONE cterm=bold
hi ModeMsg       guifg=#c9b8f0 guibg=NONE gui=bold ctermfg=183 ctermbg=NONE cterm=bold
hi Question      guifg=#a3d9c0 guibg=NONE gui=bold ctermfg=150 ctermbg=NONE cterm=bold
hi Title         guifg=#c4b5fd guibg=NONE gui=bold ctermfg=183 ctermbg=NONE cterm=bold

" ---------- 语法 ----------
hi Comment        guifg=#6e6889 guibg=NONE gui=italic ctermfg=244 ctermbg=NONE cterm=NONE
hi Todo           guifg=#f5d78e guibg=NONE gui=bold   ctermfg=222 ctermbg=NONE cterm=bold
hi Constant       guifg=#f2b8d0 guibg=NONE gui=NONE   ctermfg=217 ctermbg=NONE cterm=NONE
hi String         guifg=#b8e0c8 guibg=NONE gui=NONE   ctermfg=150 ctermbg=NONE cterm=NONE
hi Character      guifg=#b8e0c8 guibg=NONE gui=NONE   ctermfg=150 ctermbg=NONE cterm=NONE
hi Number         guifg=#f2b8d0 guibg=NONE gui=NONE   ctermfg=217 ctermbg=NONE cterm=NONE
hi Boolean        guifg=#f2b8d0 guibg=NONE gui=NONE   ctermfg=217 ctermbg=NONE cterm=NONE
hi Float          guifg=#f2b8d0 guibg=NONE gui=NONE   ctermfg=217 ctermbg=NONE cterm=NONE
hi Identifier     guifg=#d8d3ea guibg=NONE gui=NONE   ctermfg=252 ctermbg=NONE cterm=NONE
hi Function       guifg=#9ecbf0 guibg=NONE gui=NONE   ctermfg=110 ctermbg=NONE cterm=NONE
hi Statement      guifg=#c4b5fd guibg=NONE gui=NONE   ctermfg=183 ctermbg=NONE cterm=NONE
hi Conditional    guifg=#c4b5fd guibg=NONE gui=NONE   ctermfg=183 ctermbg=NONE cterm=NONE
hi Repeat         guifg=#c4b5fd guibg=NONE gui=NONE   ctermfg=183 ctermbg=NONE cterm=NONE
hi Label          guifg=#c4b5fd guibg=NONE gui=NONE   ctermfg=183 ctermbg=NONE cterm=NONE
hi Operator       guifg=#a78bfa guibg=NONE gui=NONE   ctermfg=177 ctermbg=NONE cterm=NONE
hi Keyword        guifg=#c4b5fd guibg=NONE gui=NONE   ctermfg=183 ctermbg=NONE cterm=NONE
hi Exception      guifg=#c4b5fd guibg=NONE gui=NONE   ctermfg=183 ctermbg=NONE cterm=NONE
hi PreProc        guifg=#cba6f7 guibg=NONE gui=NONE   ctermfg=177 ctermbg=NONE cterm=NONE
hi Include        guifg=#cba6f7 guibg=NONE gui=NONE   ctermfg=177 ctermbg=NONE cterm=NONE
hi Define         guifg=#cba6f7 guibg=NONE gui=NONE   ctermfg=177 ctermbg=NONE cterm=NONE
hi Macro          guifg=#cba6f7 guibg=NONE gui=NONE   ctermfg=177 ctermbg=NONE cterm=NONE
hi PreCondit      guifg=#cba6f7 guibg=NONE gui=NONE   ctermfg=177 ctermbg=NONE cterm=NONE
hi Type           guifg=#9ab8f5 guibg=NONE gui=NONE   ctermfg=111 ctermbg=NONE cterm=NONE
hi StorageClass   guifg=#9ab8f5 guibg=NONE gui=NONE   ctermfg=111 ctermbg=NONE cterm=NONE
hi Structure      guifg=#9ab8f5 guibg=NONE gui=NONE   ctermfg=111 ctermbg=NONE cterm=NONE
hi Typedef        guifg=#9ab8f5 guibg=NONE gui=NONE   ctermfg=111 ctermbg=NONE cterm=NONE
hi Special        guifg=#f0b3e0 guibg=NONE gui=NONE   ctermfg=218 ctermbg=NONE cterm=NONE
hi SpecialChar    guifg=#f0b3e0 guibg=NONE gui=NONE   ctermfg=218 ctermbg=NONE cterm=NONE
hi Tag            guifg=#f0b3e0 guibg=NONE gui=NONE   ctermfg=218 ctermbg=NONE cterm=NONE
hi Delimiter      guifg=#8f88a8 guibg=NONE gui=NONE   ctermfg=246 ctermbg=NONE cterm=NONE
hi SpecialComment guifg=#8a84a6 guibg=NONE gui=italic ctermfg=245 ctermbg=NONE cterm=NONE
hi Debug          guifg=#f28b9b guibg=NONE gui=NONE   ctermfg=203 ctermbg=NONE cterm=NONE
hi Underlined     guifg=#9ecbf0 guibg=NONE gui=underline ctermfg=110 ctermbg=NONE cterm=underline
hi Ignore         guifg=NONE    guibg=NONE gui=NONE   ctermfg=NONE ctermbg=NONE cterm=NONE
hi Error          guifg=#f28b9b guibg=NONE gui=undercurl ctermfg=203 ctermbg=NONE cterm=underline

" ---------- diff ----------
hi DiffAdd       guifg=#a3d9c0 guibg=#1d2b26 gui=NONE ctermfg=150 ctermbg=235 cterm=NONE
hi DiffChange    guifg=#f5d78e guibg=#2b261d gui=NONE ctermfg=222 ctermbg=235 cterm=NONE
hi DiffDelete    guifg=#f28b9b guibg=#2b1d22 gui=NONE ctermfg=203 ctermbg=235 cterm=NONE
hi DiffText      guifg=#c4b5fd guibg=#2a2440 gui=NONE ctermfg=183 ctermbg=60  cterm=NONE

" ---------- 诊断 / LSP ----------
hi CocErrorSign        guifg=#f28b9b guibg=NONE gui=bold ctermfg=203 ctermbg=NONE cterm=bold
hi CocWarningSign      guifg=#f5d78e guibg=NONE gui=bold ctermfg=222 ctermbg=NONE cterm=bold
hi CocInfoSign         guifg=#9ab8f5 guibg=NONE gui=bold ctermfg=111 ctermbg=NONE cterm=bold
hi CocHintSign         guifg=#9ecbf0 guibg=NONE gui=bold ctermfg=110 ctermbg=NONE cterm=bold
hi CocErrorHighlight   guifg=NONE guibg=NONE gui=undercurl guisp=#f28b9b ctermfg=NONE ctermbg=NONE cterm=underline
hi CocWarningHighlight guifg=NONE guibg=NONE gui=undercurl guisp=#f5d78e ctermfg=NONE ctermbg=NONE cterm=underline
hi CocInfoHighlight    guifg=NONE guibg=NONE gui=undercurl guisp=#9ab8f5 ctermfg=NONE ctermbg=NONE cterm=underline
hi CocHintHighlight    guifg=NONE guibg=NONE gui=undercurl guisp=#9ecbf0 ctermfg=NONE ctermbg=NONE cterm=underline

" ---------- inlay hints（参数名提示） ----------
" 无背景、灰紫斜体，比注释亮一档，保证可读
hi CocInlayHint          guifg=#9a92b8 guibg=NONE gui=italic ctermfg=246 ctermbg=NONE cterm=NONE
hi CocInlayHintParameter guifg=#a89ed0 guibg=NONE gui=italic ctermfg=182 ctermbg=NONE cterm=NONE
hi CocInlayHintType      guifg=#8fb8e0 guibg=NONE gui=italic ctermfg=110 ctermbg=NONE cterm=NONE

" ---------- termdebug ----------
hi termdebugPC guifg=NONE guibg=#332a4a gui=NONE ctermfg=NONE ctermbg=60 cterm=NONE
hi Breakpoint  guifg=#f28b9b guibg=NONE gui=bold ctermfg=203 ctermbg=NONE cterm=bold

" ---------- quickfix ----------
hi qfFileName guifg=#9ecbf0 guibg=NONE gui=NONE ctermfg=110 ctermbg=NONE cterm=NONE
hi qfLineNr   guifg=#6e6889 guibg=NONE gui=NONE ctermfg=244 ctermbg=NONE cterm=NONE
