# vimdot

xy770 的 Vim / C++23 / Python / Markdown / Xidian Python OJ 配置。

## 全新安装

```bash
git clone git@github.com:xy770/vimdot.git ~/.vim
cd ~/.vim
./install.sh
```

`install.sh` 会：

- 备份旧的 `~/.vimrc`，软链到本仓库
- 建立 `~/.config/c-template`、`~/.config/cpp-template` 兼容软链
- 把 `newc` / `newcpp` / `poj` 加载到 `~/.zshrc`
- 检查可选依赖，缺依赖只警告
- 安装 Vim 插件
- 引导登录 Python OJ（密码不保存）

## 更新

```bash
cd ~/.vim
./update.sh
```

或者手动：

```bash
cd ~/.vim
git pull
./install.sh
```

重复执行是安全的。

## 依赖

### Arch

```bash
sudo pacman -S --needed vim git nodejs npm clang clang-tools gdb make cmake ninja bear python uv chafa
uv tool install ruff
```

### Termux

```bash
pkg install vim git nodejs clang gdb make cmake ninja python uv chafa
uv tool install ruff
```

Termux 通常没有 `gcc`，C 模板会自动使用 `clang`。

## 目录

```text
~/.vim/
├── vimrc                 # 主配置
├── coc-settings.json     # clangd / pyright
├── install.sh            # 安装 / 更新
├── update.sh             # git pull + install
├── README.md
├── docs/
│   └── vim-manual.md     # 手册
├── shell/
│   ├── projects.zsh      # newc / newcpp / newpy / poj
│   └── poj.py            # Xidian Python OJ TUI
├── templates/
│   ├── c/
│   └── cpp/
├── colors/
├── autoload/plug.vim
└── plugged/              # git 忽略
```

## Python OJ

```bash
poj            # curses TUI（j/k 移动，{/} 跳未写题目，zz 居中）
poj login      # 登录
poj status     # 最近提交
poj sync       # git add/commit/push 当前工作区
poj doctor     # 自检登录 / 工作区 / 题库
poj root       # 查看当前题目工作区
poj root PATH  # 切换题目工作区
captcha --open # 平板 Termux 看验证码（~/Documents/Others/materia）
```

`install.sh` 会引导选择题目保存目录：

- 目录不存在：自动 `git clone git@github.com:xy770/python_oj.git`
- 已存在且是 git 仓库：先 `git pull --ff-only`
- 已存在但不是 git 仓库：警告，不自动覆盖

工作区路径保存在 `~/.config/poj/root`。  
提交并 `Accepted` 后会自动 commit + push；不想自动推送用 `POJ_GIT=0`。

Vim 里 Python 文件：

```text
Space r   运行
Space d   pdb
Space F   ruff format
Space l   ruff check
Space u   提交到 OJ（手动填验证码）
Space H   开/关内联提示
```

验证码优先用 kitty / iTerm2 图形协议显示，像 Yazi 一样清楚；`chafa` / ANSI 只是最后的回退。密码只用于换取 cookie，不写入磁盘。

这个工具只负责浏览、编辑、提交你自己写的代码，不会自动生成答案或绕过验证码。

## 自检

```vim
:VimDoctor
```

## 手册

```bash
vim ~/.vim/docs/vim-manual.md
```
