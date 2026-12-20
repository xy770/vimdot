# xy770 的 Vim 手册

> 适用环境：Arch Linux / Termux，Vim 9.2，`leader = 空格`  
> 主要用途：C / C++23 开发、Termdebug 调试、Markdown 阅读  
> 配置仓库：`~/.vim`（`git@github.com:xy770/vimdot.git`）  
> 本手册：`~/.vim/docs/vim-manual.md`  
> 更新：2026-11-28

---

## 目录

1. [一分钟速查](#一分钟速查)
2. [配置结构、依赖与迁移](#配置结构依赖与迁移)
3. [基础设置与键位约定](#基础设置与键位约定)
4. [C / C++23 工作流](#c--c23-工作流)
5. [Python 工作流](#python-工作流)
6. [Xidian Python OJ 工具（poj）](#xidian-python-oj-工具poj)
7. [调试工作流](#调试工作流)
8. [68 键键盘专题](#68-键键盘专题)
9. [Ctrl-V 块操作详解](#ctrl-v-块操作详解)
10. [高阶编辑技巧](#高阶编辑技巧)
11. [Markdown 使用](#markdown-使用)
12. [组合技与练习清单](#组合技与练习清单)
13. [排错速查](#排错速查)
14. [依赖清单](#依赖清单)

---

## 一分钟速查

### 最常用

| 操作 | 键位 |
|---|---|
| 保存 | `Space w` |
| 退出 | `:q` / `:qa` / `:qa!` |
| 项目内搜索光标下单词 | `Space /` |
| 编译 | `Space m` |
| 运行 | `Space r` |
| 编译 + 调试 | `Space d` |
| 直接调试（不编译） | `Space D` |
| 断点 | `Space p` |
| 继续 | `Space g` |
| 单步跳过 | `Space n` |
| 单步进入 | `Space i` |
| 跳出函数 | `Space o` |
| 停止 | `Space s` |
| 查看变量 | `Space v` |
| Markdown 渲染预览 | `Space m p` |
| 打开 Markdown 图片 | `Space m i` |
| 重启 clangd | `Space c r` |

### 调试时切窗口

```
Ctrl-W p        上一个窗口（代码 ↔ gdb 最常用）
Ctrl-W w        下一个窗口
Ctrl-W h/j/k/l  按方向切
Ctrl-W =        所有窗口等高
```

### Python

| 操作 | 键位 |
|---|---|
| 运行当前文件 | `Space r` |
| pdb 调试 | `Space d` |
| ruff 格式化 | `Space F` |
| ruff lint 到 quickfix | `Space l` |
| 提交到 OJ | `Space u` |
| 创建项目 | `newpy 项目名` |

---

## 配置结构、依赖与迁移

### 文件结构

```text
~/.vim/
├── vimrc                 # 主配置
├── coc-settings.json     # clangd / coc 配置
├── install.sh            # 安装 / 迁移脚本
├── update.sh             # git pull + install
├── README.md
├── docs/
│   └── vim-manual.md     # 本手册
├── switch_pair.py        # 头文件 / 源文件 / 模块互跳
├── shell/
│   ├── projects.zsh      # newc / newcpp / newpy / poj
│   └── poj.py            # Python OJ TUI
├── templates/
│   ├── c/                # C 项目模板
│   └── cpp/              # C++23 模块项目模板
├── colors/
│   └── darklavender.vim
├── autoload/
│   └── plug.vim
└── plugged/              # 插件，git 忽略
```

`~/.vimrc` 是软链接：

```text
~/.vimrc -> ~/.vim/vimrc
```

模板目录也做了软链接，旧路径继续可用：

```text
~/.config/c-template   -> ~/.vim/templates/c
~/.config/cpp-template -> ~/.vim/templates/cpp
```

### 迁移到新机器

```bash
git clone git@github.com:xy770/vimdot.git ~/.vim
cd ~/.vim
./install.sh
```

`install.sh` 会做这些事：

1. 确认 `vim` 存在。
2. 如果仓库不在 `~/.vim`，把 `~/.vim` 软链到仓库。
3. 备份旧的 `~/.vimrc`，再软链到仓库里的 `vimrc`。
4. 建立模板软链接，兼容旧的 `~/.config/*-template` 路径。
5. 把 `newc` / `newcpp` / `poj` 的加载语句写入 `~/.zshrc`（可重复执行）。
6. 检查可选依赖，缺少时只警告，不阻止 Vim 启动。
7. 尝试 `:PlugInstall` 安装插件。
8. 引导选择 `poj` 题目工作区：
   - 不存在则 `git clone` 到指定目录
   - 已存在且是 git 仓库则先 `git pull --ff-only`
   - 已存在但不是 git 仓库则警告，不覆盖
9. 引导登录 Python OJ（密码不保存）。

> Termux 上 `.zshrc` 里 Arch 专用的 starship / yazi / 系统 zsh 插件路径可能不存在，那部分与 Vim 无关，按需删改即可；`newc` / `newcpp` 的加载语句由 `install.sh` 负责。

### 缺少依赖时的行为

| 缺少 | 结果 |
|---|---|
| `node` | 不加载 coc.nvim，Tab 补全保持普通 Vim 行为 |
| `clangd` | coc 能启动，但没有 C/C++ LSP |
| `gdb` | `Space d` / `Space D` 会明确提示缺少 gdb |
| `make` | `Space m` / `Space r` 会明确提示缺少 make |
| `gcc` | C 模板自动改用 `clang`（Makefile 里已做回退） |
| `clang++` | `newcpp` 会拒绝创建，因为 C++ 模块需要 clang++ |
| `cmake` / `ninja` | `newcpp` 会列出缺少项 |
| `bear` | `newc` 跳过 compdb，只是 clangd 索引不完整 |
| `python3` | `switch_pair.py` 不加载，`Space a` 不生效 |
| `man` | `K` 不映射，普通 K 行为保留 |
| vim-plug | 不加载插件，基础编辑和调试映射仍可用 |

### 自检

打开 Vim：

```vim
:VimDoctor
```

会打开一个临时 Markdown 分屏，列出：

- Vim 版本与 `+terminal` / `+clipboard` / `+python3` / `+conceal` / `+persistent_undo`
- `node`、`clangd`、`gdb`、`make`、`gcc`、`clang++`、`cmake`、`ninja`、`bear`、`python3`、`man`
- Arch / Termux 安装建议
- 配置路径

### 让 git 带上所有必要文件

```bash
cd ~/.vim
git status
git add -A
git commit -m "vim: portable config, markdown, debug and termux support"
```

> 注意：`switch_pair.py`、`shell/projects.zsh`、`templates/` 以前不在 git 里，迁移前要确认已经提交。`plugged/` 和 `undo/` 由 `.gitignore` 忽略，不需要提交。

---

## 基础设置与键位约定

### leader

```vim
let mapleader = ' '
```

所有 `Space x` 都是 `<leader>x`，不是字面空格。

### 保存与搜索

| 键 | 作用 |
|---|---|
| `Space w` | `:update`，有改动才写盘 |
| `Space h` | 取消搜索高亮 |
| `Space /` | 当前单词 `vimgrep` 到 quickfix |
| `]q` / `[q` | quickfix 下一个 / 上一个 |
| `Space co` / `Space cc` | 打开 / 关闭 quickfix |

### 剪贴板策略

- 没有设置 `clipboard=unnamedplus`。
- `d`、`dd`、`x` 默认只进 Vim 内部寄存器，不污染系统剪贴板。
- `y`、`yy`、`Y` 会写入系统剪贴板 `"+`。
- 没有 `+clipboard` 或 SSH 无图形环境时，自动退回普通 Vim 寄存器。

### 撤销

- `u` 撤销，`Ctrl-R` 重做。
- 已开启 `undofile`，关闭文件再打开仍可撤销。
- 撤销文件在 `~/.vim/undo/`。

### 方向键

方向键已禁用，强制使用 `h/j/k/l`。

---

### 普通 / Visual 模式自动切英文（fcitx5 + Rime）

`vimrc` 里的规则：

- 进入 `v` / `V` / `Ctrl-V` → 英文
- 离开 Insert 回到 Normal → 英文
- Insert 模式不动，需要中文时按左 Shift

优先使用 Rime 自己的 DBus 接口（对应左 Shift 切的 `abc` / `雾`）：

```bash
busctl --user call org.fcitx.Fcitx5 /rime org.fcitx.Fcitx.Rime1 SetAsciiMode b true
```

如果 Rime 接口不可用，再回退到：

```bash
fcitx5-remote -c
```

相关函数在 `vimrc` 末尾的 `vim_kiss_ime` augroup 里。  
只在 Terminal / Linux 上生效，Termux 没有 fcitx5 会自动跳过。

---

## C / C++23 工作流

### 创建项目

```bash
newc myproj          # C11 项目
newcpp myproj        # C++23 模块项目
newcpp myproj 26     # C++26（Draft，特性随 Clang 版本）
```

`newcpp` 会：

1. 复制模板。
2. 生成 `compile_commands.json`。
3. **完整构建一次**，把 std 模块的 BMI 和 modmap 准备好。
4. 这样 clangd 第一次打开就能识别 `import std;`，不需要先运行一次。

### 项目结构

```text
myproj/
├── CMakeLists.txt       # C++ 项目
├── Makefile             # 统一入口
├── .clangd              # clangd 补充参数
├── src/main.cpp
├── modules/hello.cppm
├── modules/hello_impl.cpp
├── include/
└── build/
```

C 项目：

```text
myproj/
├── Makefile
├── src/main.c
├── include/
└── build/
```

### 构建命令

| 命令 | 作用 |
|---|---|
| `make` / `make build` | 编译 |
| `make run` | 编译并运行 |
| `make clean` | 清理 |
| `make compdb` | 生成 / 链接 `compile_commands.json` |
| `make fmt` | C++ 项目格式化（需要 clang-format） |

Vim 内：

| 键 | 作用 |
|---|---|
| `Space m` | 编译，失败自动打开 quickfix |
| `Space r` | 在终端里 `make run` |
| `Space mc` | `make clean` |
| `Space mg` | `make compdb` |

### 为什么 C++ 项目默认是 Debug

`CMakeLists.txt` 里：

```cmake
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Debug CACHE STRING "Build type" FORCE)
endif()
```

`Debug` 会带 `-g`。没有 `-g` 时，GDB 能加载程序，但没有源码行表，按断点会报：

```text
No symbol table is loaded. Use the "file" command.
```

如果你改了 `CMakeLists.txt` 或切换了构建类型，重新构建：

```bash
make clean
make compdb
make build
```

### C++23 模块与 import std

模板使用：

```cpp
export module hello;

import std;

export namespace hello {
    constexpr int square(int x) noexcept { return x * x; }
    void greet(const std::string& who);
}
```

```cpp
import std;
import hello;

int main() {
    hello::greet("modern C++");
}
```

`modules/hello.cppm` 必须放在 CMake 的 `CXX_MODULES` FILE_SET 中，否则 CMake 不会扫描模块：

```cmake
target_sources(app PRIVATE
    FILE_SET CXX_MODULES
    BASE_DIRS modules
    FILES modules/hello.cppm
)
```

### LSP 键位

| 键 | 作用 |
|---|---|
| `gd` | 跳定义 |
| `gy` | 跳类型定义 |
| `gi` | 跳实现 |
| `gr` | 查引用 |
| `Space rn` | 重命名 |
| `Space ac` | code action |
| `]g` / `[g` | 下一个 / 上一个诊断 |
| `K` | `man 3` 当前单词 |
| `Space cr` | 重启 clangd |
| `Space H` | 开/关内联提示（inlay hints） |

### clangd 不工作时

1. 确认项目根有 `compile_commands.json`：

   ```bash
   make compdb
   ```

2. 确认 `build/` 里有 std 模块的 `.bmi` / `.modmap`：

   ```bash
   make build
   ```

3. Vim 里按 `Space cr` 重启 clangd。

4. 再不行看 clangd 日志：

   ```vim
   :CocCommand clangd.restart
   :CocList diagnostics
   ```

### `newc` / `newcpp` 的依赖检查

`newc` 需要：

```text
make + (gcc 或 clang)
```

`bear` 可选，只影响 `compile_commands.json`。

`newcpp` 需要：

```text
make cmake ninja clang++
```

缺少时会直接告诉你 Arch / Termux 的安装命令，而不是只抛一个 `command not found`。

---

### 读 CPython / 标准库源码

`set` 这类内建类型不是 Python 文件，而是 C 实现：

```text
~/Documents/Python/cpython/Objects/setobject.c
```

在 Vim 里打开它时，LSP 是 `clangd`，不是 pyright。直接打开会报一堆找不到 `Python.h`、`pycore_*.h` 的错误，因为 CPython 源码还没 configure/build，没有 `compile_commands.json`。

通法：

```bash
cd ~/Documents/Python/cpython
./configure --with-pydebug --without-ensurepip
bear -- make -j$(nproc)
```

完成后根目录会有：

```text
compile_commands.json
pyconfig.h
python
```

clangd 会自动找到 `compile_commands.json`，`Objects/setobject.c` 的 `Python.h` / `pycore_*.h` 就能正常解析。`./python` 也可以直接运行。

CPython 的 `Include/cpython/*.h` 是私有头文件，单独打开会报：

```text
this header file must not be included directly
unknown type name 'Py_ssize_t'
```

通用处理是给它一个“前缀头”：先 `#include "Python.h"`，再定义对应的 `Py_CPYTHON_*_H` guard，然后在 `.clangd` 里：

```yaml
CompileFlags:
  Add:
    - -include
    - /path/to/prefix.h
```

当前 CPython 检出里已经放了：

```text
.clangd
.vim/cpython-prefix.h
```

所以直接打开 `Include/cpython/setobject.h` 也不会再红一片。其他私有头文件可以照这个套路，给对应 guard 加一行 `#define`。

如果是 `Lib/*.py` 里的标准库源码，pyright 会用它自己的 typeshed 去对 CPython 内部实现，出现大量误报。可以在 CPython 工作区放一个本地 coc 配置：

```text
~/Documents/Python/cpython/.vim/coc-settings.json
```

```json
{
  "python.analysis.typeCheckingMode": "off",
  "python.analysis.diagnosticMode": "openFilesOnly",
  "python.analysis.exclude": [
    "Lib/test/**",
    "Lib/idlelib/**",
    "Lib/lib2to3/**",
    "Tools/**"
  ]
}
```

这样保留跳转/补全，但不再把 CPython 内部实现当普通业务代码做严格类型检查。

注意：在普通 Python 代码里 `gd` 到 `set`，pyright 会跳到 typeshed 的 `builtins.pyi`，不会跳到 `setobject.c`。要看真实实现，直接打开 `Objects/setobject.c`。

`bear` 也可以用于任何 C/C++ 源码树：

```bash
bear -- make -j$(nproc)
```

或者用 CMake 的 `CMAKE_EXPORT_COMPILE_COMMANDS=ON`。核心就是让 `clangd` 有 `compile_commands.json`。

---

## Python 工作流

### 工具链

KISS 方案只加三样：

| 工具 | 用途 |
|---|---|
| `uv` | 创建项目、虚拟环境、依赖管理、运行 |
| `coc-pyright` | 类型检查、补全、跳转、诊断 |
| `ruff` | 格式化 + lint |

不装 `black`、`isort`、`flake8`、`mypy`，因为它们的功能已经被 `ruff` 和 `pyright` 覆盖。

### 创建项目

```bash
newpy myproj
```

`newpy` 实际执行：

```bash
uv init --app --no-package --vcs git myproj
cd myproj
uv venv
```

生成：

```text
myproj/
├── pyproject.toml
├── .python-version
├── README.md
├── main.py
├── .venv/
└── .git/
```

### 依赖管理

```bash
uv add requests          # 加运行时依赖
uv add --dev pytest      # 加开发依赖
uv remove requests
uv sync                  # 按 lock 同步环境
uv run python main.py    # 在项目环境里运行
```

不要用 `pip install` 往系统 Python 里装包，Arch 的 Python 是 externally managed，会直接报错。

### Vim 键位

只能在 Python 文件里生效（buffer-local）：

| 键 | 作用 |
|---|---|
| `Space r` | 保存并用项目 `.venv/bin/python` 运行当前文件 |
| `Space d` | 保存并用 `python -m pdb` 启动当前文件 |
| `Space F` | `ruff format` 当前文件 |
| `Space l` | `ruff check` 当前文件，结果进 quickfix |
| `Space u` | 提交到 Xidian OJ（需要 `.poj.json`） |

`Space r` 的 Python 解释器查找顺序：

1. 当前目录的 `.venv/bin/python`
2. 当前文件目录的 `.venv/bin/python`
3. `python3`
4. `python`

### pdb 常用命令

进入 `Space d` 后，在终端窗口里：

```text
n        下一行
s        进入函数
c        继续
q        退出
b 12     在第 12 行下断点
p x      打印 x
pp obj   漂亮打印
l        看附近代码
where    看调用栈
```

或者代码里写 `breakpoint()`，再用 `Space r` 运行，也会进 pdb。

### ruff

```bash
uv tool install ruff       # 安装一次
ruff format main.py
ruff check main.py
ruff check --fix main.py
```

Vim 里：

```text
Space F    格式化
Space l    lint 到 quickfix
]q / [q    在 quickfix 里跳
```

`ruff` 的配置写在项目 `pyproject.toml`：

```toml
[tool.ruff]
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I"]
```

### LSP

安装扩展：

```vim
:CocInstall coc-pyright
```

检查已安装扩展：

```vim
:CocList extensions
```

常用键和 C/C++ 一致：

```text
gd     跳定义
gy     跳类型定义
gr     查引用
Space rn  重命名
]g / [g   诊断
K       pydoc 查当前单词
Space cr  重启 coc / clangd / pyright
Space H   开/关内联提示
```

如果项目使用 `.venv` 而 pyright 没识别，可以在项目根创建本地配置：

```vim
:CocLocalConfig
```

然后设置绝对路径：

```json
{
  "python.pythonPath": "/home/xy770/Documents/Python/myproj/.venv/bin/python"
}
```

这是 coc 的项目级配置，不会影响其他项目。

### 为什么默认能跑

`coc-settings.json` 里已经设置：

```json
"python.pythonPath": "python3",
"python.analysis.typeCheckingMode": "basic",
"python.analysis.autoImportCompletions": true,
"python.analysis.diagnosticMode": "openFilesOnly",
"python.linting.ruffEnabled": true,
"python.formatting.provider": "ruff"
```

`openFilesOnly` 避免大项目一打开就全量分析，适合 KISS。

### Termux

```bash
pkg install python uv
uv tool install ruff
```

`coc-pyright` 仍然需要 `node`：

```bash
pkg install nodejs
```

没有 node 时，Python 文件仍可用 `Space r` / `Space d` / `Space F` / `Space l`，只是没有 LSP 补全。

---

## Xidian Python OJ 工具（poj）

`poj` = Python OJ。它是一个 **TUI + Vim 的解题工作流**，不是自动答题器：

- 浏览题目、看题、在 Vim 里写代码
- 运行、格式化、lint
- 在终端里显示验证码，**手动输入**后提交你自己的代码
- 轮询评测结果

它不会生成答案，也不会绕过验证码。

### 位置

`poj.py` 是 Vim 仓库的一部分：

```text
~/.vim/shell/poj.py
```

题目工作区默认是：

```text
~/Documents/Python/python_oj/
```

`install.sh` 会引导选择目录；如果不存在会自动 `git clone`，如果已经存在会先 `git pull --ff-only`。也可以手动：

```bash
poj root          # 查看当前目录
poj root ~/path   # 切换到已克隆的仓库
```

终端里直接：

```bash
poj
```

### TUI

`poj` 自带一个很小的 **curses TUI**，模式按 Vim 来：

```text
NORMAL
  j / k          上下移动
  g / G          顶部 / 底部
  } / {          下一个 / 上一个未写题目（类似 Vim 跳空行）
  zz             当前题目居中（类似 Vim 的 zz）
  Ctrl-D/U       半页
  Ctrl-F/B       整页
  Enter / o      用 Vim 打开
  s              提交当前题
  /              搜索（进入 INSERT）
  i / a          编辑过滤（进入 INSERT）
  v              可视选择
  :              命令行（:q 退出）
  r              刷新题目
  q              退出

INSERT
  输入过滤
  Enter          应用过滤，回 NORMAL
  Esc            取消，回 NORMAL

VISUAL
  j / k          扩展选择
  zz             当前题目居中
  Enter          依次用 Vim 打开选中题
  d              批量准备选中题（建目录、写题面）
  Esc / v        取消

COMMAND
  :q / :q!       退出
  :r             刷新
  :e [id]        打开
  :s [id]        提交
  :login         登录
  :logout        退出登录
  :filter X      过滤
  :clear         清空过滤
  :help          帮助
```

按 `v` 进入 VISUAL 后，底部会显示 `-- VISUAL --` 和选中数量；按 `:` 进入 COMMAND 后，底部显示 `:` 输入行。

`{` / `}` 用来在题目之间跳过已经做过的题：题库列表里打了 ✓（OJ 已 Accepted）的题目直接算写过，即使本地还没同步代码；没有 ✓ 且本地 `main.py` 不存在或还是模板（含“写你自己的代码”）的才算未写。到边界时提示“没有更多未写的题目”。

选中的题目会自动：

1. 找到已有目录，或创建 `<题号>_<标题>/`
2. 写 `problem.md`
3. 保留已有 `main.py`，没有就创建模板
4. 写 `.poj.json` 记录题号
5. 执行 `vim -O main.py problem.md`

Vim 退出后回到题目列表，可以继续看下一题。

### Vim 快捷上传

在 Python 文件里：

```text
Space u
```

会打开一个终端窗口运行：

```bash
poj submit <当前文件>
```

流程：

1. 自动读取同目录 `.poj.json` 得到题号
2. 下载验证码到 `~/.cache/poj/vcode.gif`
3. **在终端里显示验证码**（优先真正的图形协议，像 Yazi 一样清楚）：
   - kitty / WezTerm / Ghostty：直接发送 kitty graphics protocol
   - iTerm2：OSC 1337 inline image
   - `timg` / `viu`：自动选择 kitty/sixel/iterm2
   - `chafa`：终端符号/协议回退
   - 最后才是 Pillow ANSI / `img2txt` / `imv` 图形窗口
4. 终端里手动输入验证码
5. 提交，等待结果

验证码错误会重新给一张，最多 3 次。普通提交被 WAF 重置时会自动改用 Encoded Submit。

### 平板 Termux 看验证码

现在 `poj` 会自动启动验证码服务，**不需要再手动运行 `captcha`**。

#### Android App

安装：

```bash
adb install -r ~/Documents/Others/materia/poj-captcha.apk
```

使用：

1. 打开 **POJ 验证码** App（默认地址 `http://127.0.0.1:8765`）
2. 在 Termux 里正常执行：

   ```bash
   poj submit main.py
   ```

   或 Vim 里按 `Space u`

3. `poj` 取到验证码后会自动在 `127.0.0.1:8765` 提供图片
4. App 自动检测并显示验证码
5. 回 Termux 输入验证码，提交完成后服务自动关闭

如果 `poj` 跑在电脑上、App 在平板：

```bash
POJ_CAPTCHA_HOST=0.0.0.0 poj submit main.py
```

App 地址改成电脑的局域网地址 `http://192.168.x.x:8765`。

#### 网页查看器（可选）

不装 App 也可以直接看网页：

```bash
captcha --open
```

它会启动网页服务并打开浏览器。此时再运行 `poj submit`，`poj` 会检测到 8765 已被占用并直接复用这个服务。

或者不手动启动，直接 `poj submit` 后浏览器打开：

```text
http://127.0.0.1:8765/
```

`poj` 自动启动的服务也提供这个简单页面。

如果 `poj` 跑在电脑上、平板浏览器在另一台设备看：

```bash
POJ_CAPTCHA_HOST=0.0.0.0 poj submit main.py
```

浏览器打开电脑的 `http://192.168.x.x:8765/`。

### 自动 commit / push

题目工作区是一个独立 git 仓库：

```text
~/Documents/Python/python_oj
remote: git@github.com:xy770/python_oj.git
```

提交并拿到 `Accepted` 后，`poj` 会自动：

```bash
git add -A
git commit -m "poj: <题号> <标题> Accepted"
git push
```

手动同步：

```bash
poj sync
```

关闭自动推送：

```bash
POJ_GIT=0 poj
```

`.venv/`、`__pycache__/`、`*.pyc` 已在 `.gitignore` 里。

### 常用命令

```bash
poj                 # TUI
poj open 1000       # 直接打开题号 1000
poj preview 1000    # 只打印题目描述
poj status          # 最近提交
poj submit main.py  # 提交当前文件
poj submit-id 1000  # 提交 1000 题项目里的 main.py
poj login           # 重新登录
poj logout          # 删除 cookie
poj refresh         # 刷新题目缓存
poj doctor          # 自检登录 / 工作区 / 题库
```

`poj` 同时有一个启动器：

```text
~/.vim/shell/poj -> ~/.local/bin/poj
```

它优先用系统 Python，避免坏掉的 venv 影响 TUI。

### 登录

`install.sh` 会在最后引导登录：

```text
现在登录 Python OJ？[y/N]
```

也可以随时：

```bash
poj login
```

密码只用于换取 cookie，不会保存。保存的是：

```text
~/.cache/poj/cookies.txt    # 会话 cookie，chmod 600
~/.cache/poj/user.txt       # 用户名
```

环境变量：

```bash
POJ_USER=你的学号 POJ_PASS=你的密码 poj status
```

### 依赖

| 依赖 | 用途 | 是否必需 |
|---|---|---|
| Python 3 | 运行 `poj.py` | 必需 |
| vim | 编辑 | 必需 |
| chafa | 终端验证码回退 | 可选 |
| Pillow | GIF 转 PNG，给 kitty/iTerm2 用；也是最后回退 | 推荐 |
| timg / viu / kitty | 其他终端图片协议 | 可选 |
| img2txt | 终端图片回退 | 可选 |
| imv / xdg-open | 图形验证码查看 | 可选 |

Arch：

```bash
sudo pacman -S chafa
# Pillow 用系统 Python 的 python-pillow，或 uv add pillow
```

Termux：

```bash
pkg install python vim chafa
# 可选：pkg install python-pillow
```

### 题目目录

```text
~/Documents/Python/python_oj/
├── A+B Problem/          # 已有目录会按标题自动复用
│   ├── .poj.json
│   ├── main.py
│   └── problem.md
├── 1008_最大公约数/
└── ...
```

`.poj.json` 示例：

```json
{
  "id": 1008,
  "title": "最大公约数",
  "language": 6,
  "url": "https://python.xidian.edu.cn/problem.php?id=1008"
}
```

---

## 调试工作流

### 新键位

| 操作 | 键位 |
|---|---|
| 编译 + 调试 | `Space d` |
| 不编译直接调试 | `Space D` |
| 断点 | `Space p` |
| 继续 | `Space g` |
| 单步跳过 | `Space n` |
| 单步进入 | `Space i` |
| 跳出 | `Space o` |
| 停止 | `Space s` |
| 查看变量 | `Space v` |

单键备用：

```text
F8   断点开/关
F9   断点
F5   继续
F10  单步跳过
F11  单步进入
F12  跳出
S-F5 停止
```

> 68 键没有独立 F 区时，用 `Fn + F5` 或直接用 `Space + 字母`。

### 从零开始调试

1. 在项目根打开 Vim：

   ```bash
   cd ~/Documents/Cpp/myproj
   vim src/main.cpp
   ```

2. `Space m` 编译。失败会打开 quickfix，`]q` 跳下一个错误。

3. 光标移到想停的行，`Space p` 下断点。

4. `Space d` 编译并启动 Termdebug。

5. `Space g` 继续。

6. 程序停在断点后：

   - `Space n` 单步跳过
   - `Space i` 单步进入
   - `Space o` 跳出
   - `Space v` 查看变量

7. 切窗口：

   ```text
   Ctrl-W p   代码 ↔ gdb
   Ctrl-W w   循环
   ```

8. 结束：

   - `Space s` 停止程序
   - 在 gdb 窗口输入 `quit` 退出 gdb
   - 关闭调试窗口

### gdb 为什么是中文

当前系统：

```text
LANG=zh_CN.UTF-8
LC_MESSAGES=zh_CN.UTF-8
```

GDB 会用 `LC_MESSAGES` 本地化消息。`vimrc` 里已加：

```vim
let $LC_MESSAGES = 'C'
```

这样 Vim 启动的子进程（gdb、gcc、clangd）输出英文，错误信息更好搜、更好读。Vim 自己的界面语言不受影响。

验证：

```bash
LC_MESSAGES=C gdb -q -batch -ex 'file /nonexistent'
# /nonexistent: No such file or directory.
```

### Termdebug 窗口

Termdebug 通常有：

- 源码窗口
- gdb 窗口
- 程序 pty 窗口

gdb 窗口是 `:terminal`，默认在 Terminal-Job 模式：

```text
Ctrl-W p        仍然可用，切上一个窗口
Ctrl-W N        进入 Terminal-Normal，可滚动/复制 gdb 输出
i 或 a          回到 Terminal-Job，继续输入 gdb 命令
Ctrl-\ Ctrl-N   同样进入 Terminal-Normal
```

在 Terminal-Job 里，你自己映射的 `Ctrl-h/j/k/l` 不生效，因为它们是 Normal 模式映射；这时用 `Ctrl-W h/j/k/l`。

### 调试常见错误

| 错误 | 原因 | 解决 |
|---|---|---|
| `No symbol table is loaded` | 编译没带 `-g` | 用 Debug 构建：`make clean && make build` |
| `module 'hello' not found` | 模块没参与编译 | 检查 `CXX_MODULES FILE_SET`，重新 `make compdb && make build` |
| `module file '...bmi' not found` | std 模块 BMI 没生成 | 先 `make build`，再 `Space cr` |
| 长行时光标错位 / 内联提示不更新 | inlay hints 是虚拟文本 | 已设 `inlayHint.position=eol`、`refreshOnInsertMode=true`；不行就 `Space H` 关掉 |
| gdb 输出中文 | `LC_MESSAGES=zh_CN.UTF-8` | `vimrc` 已设置 `LC_MESSAGES=C` |
| `Termdebug` 不存在 | Vim 没编译 `+terminal` | 安装完整 Vim；`:VimDoctor` 查看 |
| 断点打不上 | 二进制路径不对 | 确认 `./build/app` 存在 |

---

## 68 键键盘专题

### 功能键不够用

68 键通常没有独立 F 区。策略：

1. 能用 `Space + 字母` 的就用 2 键组合。
2. F 键作为备用，需要时按 `Fn`。
3. 高频操作不要超过 2 键。

### 标记（marks）

标准用法：

```vim
ma        在当前位置设置标记 a
'a        跳到标记 a 所在行的行首
`a        跳到标记 a 的精确位置
''        跳回上一次跳转的位置
`.        跳回上一次修改的位置
:marks    查看所有标记
```

68 键上如果不想按反引号，用单引号 `'a` 就够了，它是行首跳转，日常最常用。

**临时标记快捷方案**（已加入配置）：

```text
mm          设置临时标记 m
Space j     跳回临时标记 m
Space J     也设置临时标记 m（给不想按 mm 的场景）
```

多个命名标记仍然用 `ma` / `'a` / `` `a ``。

### 比 marks 更常用的跳转

```vim
Ctrl-O      跳回上一个位置
Ctrl-I      前进到下一个位置
g;          跳到上一个修改点
g,          跳到下一个修改点
''          回到上一次跳转
gi          回到上次插入的位置并进入插入模式
```

`Ctrl-O` / `Ctrl-I` 是跳转历史，`g;` / `g,` 是修改历史。找“刚才改哪了”用 `g;`，找“刚才从哪跳过来的”用 `Ctrl-O`。

### 窗口切换

`Ctrl-W` 保留，不改成别的：

```text
Ctrl-W p        上一个窗口（调试时最推荐）
Ctrl-W w        下一个窗口
Ctrl-W W        上一个窗口
3 Ctrl-W w      第 3 个窗口
Ctrl-W h/j/k/l  按方向切
Ctrl-W t / b    最顶 / 最底
Ctrl-W H/J/K/L  把当前窗口移到最左/下/上/右
Ctrl-W r        轮换
Ctrl-W x        交换
Ctrl-W =        等高
Ctrl-W _        当前窗口高度拉满
Ctrl-W |        当前窗口宽度拉满
Ctrl-W o        只保留当前
Ctrl-W T        当前窗口挪到新标签页
```

### 68 键上的替代思路

- 少用 `Esc`：`Ctrl-[` 等价于 `Esc`。
- 少用方向键：`h/j/k/l`、`w/b/e`、`f/t`、`Ctrl-O/Ctrl-I`。
- 少用 F 键：用 `Space` 前缀。
- 多用文本对象：`ciw`、`ci(`、`ci"`，比移动光标再删快。
- 多用 `.`：改一次，然后 `.` 重复。
- 多用 `cgn`：搜索后连续改。

---

## Ctrl-V 块操作详解

### 三种可视模式

| 键 | 模式 | 选择方式 |
|---|---|---|
| `v` | 字符可视 | 按字符 |
| `V` | 行可视 | 整行 |
| `Ctrl-V` | 块可视 | 矩形 |

### 为什么写 `//` 能同步，删 `//` 不同步

Vim 官方文档对块插入的说明：

```text
With a blockwise selection, I{string}<ESC> will insert {string} at the start
of block on every line of the block.
Works only for adding text to a line, not for deletions.
```

关键点：

1. `Ctrl-V` + `I` **只负责插入**，不负责删除。
2. 你按 `I` 后按 Backspace，Backspace 不是“块插入文本”，不会在每行回放。
3. 如果某些行比块短，`I` 不会修改那些行，所以看起来“有时同步，有时不同步”。

### 正确的块操作

| 目标 | 操作 |
|---|---|
| 删除矩形块 | `Ctrl-V` 选中 → `d` 或 `x` |
| 块内每个字符替换成同一个字符 | `Ctrl-V` 选中 → `r` → 字符 |
| 删除块并输入新内容 | `Ctrl-V` 选中 → `c` → 输入 → `Esc` |
| 每行行首插入 | `Ctrl-V` 选中 → `I` → 输入 → `Esc` |
| 每行行尾追加 | `Ctrl-V` → `$` → `A` → 输入 → `Esc` |
| 重新选中上次的块 | `gv` |
| 块的另一角 | `o` |
| 块内大小写切换 | `Ctrl-V` 选中 → `~` |
| 块内大写 / 小写 | `gU` / `gu` |

示例：删除行首 `//`

```text
Ctrl-V
j j j
d
```

示例：给多行末尾加 `;`

```text
Ctrl-V
$ 
A
;
Esc
```

`Ctrl-V` + `$` 会选择到每行行尾，`A` 在每行末尾追加。

### 行级注释 / 取消注释

块模式要求 `//` 在同一列。缩进不同时，用行级命令更稳。

选中行（`Shift-V`）后：

```vim
" 注释：保留缩进，在第一个非空白字符前加 //
:'<,'>normal! I//

" 删除行首两个字符（// 在行首时）
:'<,'>normal! 2x
```

按缩进处理：

```vim
" 注释
:'<,'>s/^\(\s*\)/\1\/\/ /

" 取消注释
:'<,'>s/^\(\s*\)\/\/ /\1/
```

整个文件：

```vim
:%s/^\(\s*\)/\1\/\/ /
:%s/^\(\s*\)\/\/ /\1/
```

`set virtualedit=block` 已开启，块选择时允许光标越过行尾，处理长短不齐的行更方便。

---

## 高阶编辑技巧

### 1. 重复与搜索

```vim
*            搜索光标下单词
#            反向搜索
g* / g#      部分单词搜索
cgn          修改下一个匹配
.            重复上一次修改
n            跳到下一个匹配
N            上一个匹配
```

**改名的经典组合**：

```text
*          搜索变量
cgn        修改下一个
输入新名字
Esc
.          改下一个
. . .      继续
```

如果某个匹配不想改，按 `n` 跳过后再按 `.`。

**重复替换**：

```vim
&            当前行重复上一次 :s
g&           整个文件重复上一次 :s
```

### 2. 文本对象

| 命令 | 作用 |
|---|---|
| `diw` / `ciw` / `yiw` | 当前单词 |
| `diW` | 当前 WORD（含标点） |
| `di(` / `ci(` / `da(` | 圆括号内 / 改 / 连括号删 |
| `di"` / `ci"` / `da"` | 双引号内 |
| `di'` / `ci'` | 单引号内 |
| `` di` `` / `` ci` `` | 反引号内 |
| `dit` / `cit` | 标签内 |
| `dap` / `dip` | 段落 |
| `das` / `dis` | 句子 |
| `gUiw` / `guiw` / `g~iw` | 单词大写 / 小写 / 反转 |
| `>i{` / `<i{` / `=i{` | 大括号内缩进 / 反缩进 / 重排 |
| `gqap` | 格式化段落 |

`f` / `t` 配合：

```vim
f,        跳到下一个逗号
3f,       跳到第 3 个逗号
;         重复上一次 f/t
,         反向重复
dt,       删到逗号前
df,       删到逗号（含）
```

### 3. 寄存器

| 寄存器 | 用途 |
|---|---|
| `"` | 默认寄存器 |
| `"0` | 最近一次 yank |
| `"1` ~ `"9` | 最近几次 delete |
| `"a` ~ `"z` | 命名寄存器 |
| `"A` ~ `"Z` | 追加到命名寄存器 |
| `"_` | 黑洞寄存器，删了不存 |
| `"+` | 系统剪贴板 |
| `".` | 上次插入的文本 |
| `":` | 上次执行的命令 |
| `"=` | 表达式寄存器 |

示例：

```vim
"_dd          删除一行，不污染寄存器
"ayy          复制到 a
"Ayy          追加到 a
"ap           粘贴 a
"0p           粘贴上一次 yank
"1p           粘贴上一次 delete
```

### 4. 宏

```vim
qa            开始录制到 a
...操作...
q             停止
@a            执行 a
@@            再执行一次
5@a           执行 5 次
qA            在已有 a 后面追加录制
```

对所有匹配行执行宏：

```vim
:g/TODO/normal! @a
```

示例：给所有 `TODO` 行末尾加 `// FIXME`：

```vim
/TODO
qa
A // FIXME
Esc
q
:g/TODO/normal! @a
```

### 5. Ex 批量操作

```vim
:g/^$/d                 删除所有空行
:v/pattern/d            删除所有不匹配 pattern 的行
:g/pattern/t$           复制所有匹配行到文件末尾
:g/pattern/m$           移动所有匹配行到文件末尾
:g/pattern/normal! @a   对所有匹配行执行宏 a

:%s/\s\+$//e            删除行尾空格
:%s/\v(\w+)\s+(\w+)/\2 \1/   交换两个单词
```

搜索替换高级写法：

```vim
:s//new/g          pattern 留空 = 复用上次搜索
&                  当前行重复上次替换
g&                 整个文件重复上次替换
:%s/foo\zsbar/baz/ 只替换 foo 后面的 bar
:%s/foo\zebar/baz/ 只替换 foo 前面的 bar
```

`\v` 是 very magic，写正则更短：

```vim
:%s/\v(\d+)\s+(\w+)/\2 = \1/
```

### 6. 跳转、标记、撤销树

```vim
ma / 'a / `a     设置 / 行首跳 / 精确跳
''               上一次跳转
`.               上一次修改
Ctrl-O / Ctrl-I  跳转历史
g; / g,          修改历史
gi               上次插入位置
gv               上次 Visual 选区
```

撤销树：

```vim
g-               回到上一个撤销状态
g+               前进
:earlier 10m     回到 10 分钟前
:later 10m       前进 10 分钟
:undolist        查看撤销分支
```

### 7. 插入模式

```vim
Ctrl-O           执行一个 Normal 命令再回插入模式
Ctrl-R           插入寄存器内容
Ctrl-R =         插入表达式结果
Ctrl-A / Ctrl-X  数字 +1 / -1
Ctrl-T / Ctrl-D  增加 / 减少缩进
Ctrl-W           删除前一个单词
Ctrl-U           删除到行首
gi               回到上次插入位置
```

示例：

```vim
Ctrl-O zz        插入时把当前行居中
Ctrl-O 0         插入时跳到行首
Ctrl-R "         插入默认寄存器内容
Ctrl-R =2+2      插入 4
```

### 8. 折叠

```vim
za      切换当前折叠
zo      打开
zc      关闭
zR      打开全部
zM      关闭全部
zr      减少折叠层级
zm      增加折叠层级
```

Markdown 已开启标题折叠（`g:markdown_folding = 1`），`zM` 可折叠所有标题。

### 9. 命令行窗口

```vim
q:       打开命令历史窗口
q/       打开搜索历史窗口
Ctrl-F   在命令行里打开命令行窗口
@:       重复上一条 Ex 命令
@@       再重复一次
```

命令行窗口里可以像编辑普通文本一样修改历史命令，回车执行。

### 10. 文件、buffer、窗口

```vim
gf            跳到光标下的文件
Ctrl-W f      分屏打开
Ctrl-W gf     新标签页打开
Ctrl-^        最近两个 buffer 切换
:b name       切换 buffer
:ls           列出 buffer
:bufdo ...    对所有 buffer 执行
:windo ...    对所有窗口执行
:tabdo ...    对所有标签页执行
```

### 11. C / C++ 专属

```vim
gd / gy / gi / gr      LSP 跳转
K                      man 3
]g / [g                诊断
Space /                项目搜索
Space m                编译
]q / [q                quickfix 跳转
%                      匹配括号
[{ / ]}                上一个 / 下一个未匹配 {
[( / ])                上一个 / 下一个未匹配 (
```

`set path` 已包含：

```text
., src/**, include/**, modules/**
```

所以 `:find`、`gf` 在项目里比较好用。

### 12. quickfix 批量

```vim
:copen
:cdo s/old/new/g | update     每个匹配位置执行
:cfdo s/old/new/g | update    每个匹配文件执行一次
```

`Space /` 搜索后，用 `:cfdo` 批量重构很方便。

---

## Markdown 使用

### 打开与高亮

`.md` 会自动识别为 `markdown`：

- 语法高亮由 Vim 自带 `syntax/markdown.vim` 提供。
- `conceallevel=2`、`concealcursor=nc`：Normal 模式隐藏 `**`、`#` 等标记，插入模式显示。
- `wrap`、`linebreak`：长行自动换行。
- `g:markdown_folding=1`：按标题折叠。
- `[[` / `]]`：跳到上一个 / 下一个标题（Vim 自带 markdown ftplugin 的映射）。

### 渲染预览与图片

在 Markdown 文件里：

```text
Space m p
```

或：

```vim
:MdPreview
```

如果系统里有 `pandoc`（现在已经有），会在右侧打开一个 terminal，运行：

```bash
pandoc -f gfm -t ansi --wrap=none <当前文件>
```

显示的是真正渲染后的 ANSI 文本：标题、粗体、列表、代码块、链接都会排版。它是静态快照，改完源码再按一次 `Space m p` 刷新。

如果 `pandoc` 不可用，会退回原来的 conceal 分屏预览。

图片用：

```text
Space m i
```

或：

```vim
:MdImage
```

它会：

1. 取光标所在行的 Markdown 图片，没有就取文件里第一张图片
2. 下载到 `~/.cache/vim-md/`
3. 用已有的 `imv` 打开；没有 `imv` 时依次尝试 `xdg-open`、`termux-open`、`kitty icat`
4. 不安装任何新包

`problem.md` 里的普通图片链接会由 `poj` 自动转成 Markdown 图片，所以 1042 这类带图的题面可以直接 `Space m i` 看。
### Markdown 小技巧

```vim
zM / zR        折叠 / 展开所有标题
za             折叠当前标题
:setlocal conceallevel=0    临时看源码
:setlocal conceallevel=2    临时看预览
gx             用系统浏览器打开光标下 URL（netrw）
```

---

## 组合技与练习清单

### 组合技 1：批量改名

```text
*          搜索变量
cgn        改下一个
输入新名字
Esc
.          改下一个
n          跳过不想改的
.
```

### 组合技 2：多行注释

```text
Shift-V
选中几行
:'<,'>s/^\(\s*\)/\1\/\/ /
```

取消：

```text
:'<,'>s/^\(\s*\)\/\/ /\1/
```

### 组合技 3：批量在行尾加分号

```text
Ctrl-V
$
A
;
Esc
```

### 组合技 4：宏处理重复结构

```text
qa
...改一行...
q
j
@a
@@
@@
```

### 组合技 5：quickfix 批量替换

```text
Space /      搜索符号
:copen
:cfdo s/old/new/g | update
```

### 组合技 6：调试循环

```text
Space m      编译
Space p      断点
Space d      调试
Ctrl-W p     回代码
Space g      继续
Space n/i/o  单步
Space v      看变量
```

### 练习清单

每天练 1~2 个，不要一次全学：

- [ ] 用 `cgn` + `.` 改名 10 次
- [ ] 用 `g;` 找刚才的修改
- [ ] 用 `Ctrl-O` / `Ctrl-I` 在跳转历史里走
- [ ] 用 `ci(` / `ci"` 改函数参数和字符串
- [ ] 用 `Ctrl-V` 删除一列 `//`
- [ ] 用 `:'<,'>normal!` 给 20 行加注释
- [ ] 用 `qa` 录制一个宏，处理 10 行
- [ ] 用 `:g/^$/d` 删除空行
- [ ] 用 `:cfdo` 批量替换
- [ ] 用 `Space J` / `Space j` 快速跳回标记
- [ ] 用 `Ctrl-W p` 在代码和 gdb 之间切换
- [ ] 用 `Space mp` 看 Markdown 预览

---

## 排错速查

| 现象 | 原因 | 解决 |
|---|---|---|
| `E492: Not an editor command: Break` | Termdebug 没启动 | 先 `Space d` 或 `Space D` |
| 按 `Space d` 后 gdb 里出现 `" 编译 + 调试"` | mapping 行尾注释被当成按键送进 gdb | 已修复：注释必须单独一行，不能写在 `:nnoremap` 行尾 |
| `E20: Mark not set` | 标记没设置 | 先 `mm` 或 `ma` |
| `No symbol table is loaded` | 没带 `-g` | Debug 构建，`make clean && make build` |
| `module 'hello' not found` | 模块没编译 | 检查 `CXX_MODULES`，重新 `make compdb && make build` |
| `module file ...bmi not found` | std BMI 没生成 | `make build`，然后 `Space cr` |
| gdb 中文 | `LC_MESSAGES` 是中文 | 已在 vimrc 设 `LC_MESSAGES=C` |
| coc 不启动 | 没 node 或没装 coc | `:VimDoctor`，`pkg install nodejs` / `pacman -S nodejs npm` |
| clangd 找不到 | 没安装或在 PATH 外 | `:VimDoctor`，`pacman -S clang` / `pkg install clang` |
| `make: command not found` | 没 make | `pacman -S make` / `pkg install make` |
| `newpy: command not found` | 没加载 shell 函数 | `source ~/.zshrc` 或运行 `install.sh` |
| `uv: command not found` | 没安装 uv | `pacman -S uv` / `pkg install uv` |
| `poj` 题目列表为空 / `请先登录` | OJ 现在要求登录才能看题库 | 运行 `poj login`；新版 `poj` 启动会自动检查登录 |
| `poj` 打不开 / 直接退出 | 登录过期、非交互终端、或 venv 坏掉 | 先运行 `poj doctor`；再 `poj login`；启动器会优先用系统 Python |
| `ruff: command not found` | 没安装 ruff | `uv tool install ruff` |
| Python 没有补全 | coc-pyright 没装或没 node | `:CocInstall coc-pyright`，`:CocList extensions` |
| Python 提示找不到包 | LSP 用错解释器 | `:CocLocalConfig` 设置 `python.pythonPath` 为 `.venv/bin/python` 绝对路径 |
| Python 运行报 `No module named ...` | 没用项目环境 | 用 `uv add` 加依赖，`Space r` 会优先用 `.venv/bin/python` |
| `bear: command not found` | 没 bear | `pacman -S bear`；Termux 可忽略 |
| 颜色不对 | 终端不支持真彩色 | `:set notermguicolors` |
| 剪贴板不可用 | 没有 `+clipboard` 或 SSH | 自动回退到 Vim 寄存器 |
| `switch_pair` 不工作 | 没有 `+python3` | `:VimDoctor`，安装带 python3 的 Vim |
| Markdown 标记不隐藏 | `conceallevel=0` | `:setlocal conceallevel=2` |
| 分屏滚动不同步 | `scrollbind` 被关掉 | 两边都 `:setlocal scrollbind` |
| F 键是媒体键 | 68 键 Fn 层 | `Fn+F5` 或用 `Space` 组合 |

---

## 依赖清单

### 必需

| 依赖 | 用途 | Arch | Termux |
|---|---|---|---|
| vim | 编辑器 | `sudo pacman -S vim` | `pkg install vim` |
| git | 迁移配置 | `sudo pacman -S git` | `pkg install git` |

### 推荐

| 依赖 | 用途 | Arch | Termux |
|---|---|---|---|
| node / npm | coc.nvim | `sudo pacman -S nodejs npm` | `pkg install nodejs` |
| clangd | C/C++ LSP | `sudo pacman -S clang` | `pkg install clang` |
| gdb | Termdebug | `sudo pacman -S gdb` | `pkg install gdb` |
| make | 构建 | `sudo pacman -S make` | `pkg install make` |
| gcc | C 编译 | `sudo pacman -S gcc` | 通常无，改用 clang |
| clang++ | C++23 模块 | `sudo pacman -S clang` | `pkg install clang` |
| cmake | C++ 项目 | `sudo pacman -S cmake` | `pkg install cmake` |
| ninja | C++ 构建 | `sudo pacman -S ninja` | `pkg install ninja` |
| uv | Python 项目 / 依赖 | `sudo pacman -S uv` | `pkg install uv` |
| ruff | Python 格式化 / lint | `uv tool install ruff` | `uv tool install ruff` |

### 可选

| 依赖 | 用途 | Arch | Termux |
|---|---|---|---|
| bear | C 项目 compdb | `sudo pacman -S bear` | 可能不可用 |
| python3 | switch_pair.py | `sudo pacman -S python` | `pkg install python` |
| man | `K` 查手册 | `sudo pacman -S man-db` | `pkg install man` |
| clang-format | `make fmt` | `sudo pacman -S clang` | `pkg install clang` |

### 一条命令安装（Arch）

```bash
sudo pacman -S --needed vim git nodejs npm clang clang-tools gdb make cmake ninja bear python uv
```

### 一条命令安装（Termux）

```bash
pkg install vim git nodejs clang clang-tools gdb make cmake ninja python uv
```

> Termux 通常没有 `gcc`，C 模板会自动使用 `clang`。  
> Termux 上 `bear` 可能不可用，只影响 C 项目的 `compile_commands.json`，不影响编译和运行。

### 迁移检查清单

```text
[ ] git clone 到 ~/.vim
[ ] ./install.sh
[ ] ~/.vimrc -> ~/.vim/vimrc
[ ] ~/.config/c-template -> ~/.vim/templates/c
[ ] ~/.config/cpp-template -> ~/.vim/templates/cpp
[ ] ~/.zshrc 里有 source ~/.vim/shell/projects.zsh
[ ] vim 打开后 :VimDoctor 没有 ✘（可选依赖可以 ✘）
[ ] :PlugInstall 成功
[ ] newc / newcpp 能创建项目
[ ] newpy 能创建 Python 项目
[ ] :CocInstall coc-pyright 成功
[ ] Space r / Space d / Space F / Space l 在 .py 文件里可用
[ ] Space d 能启动调试
[ ] Space mp 能打开 Markdown 预览
```

---

## 最后

这份配置的原则是 **KISS**：

- 能用一个内置功能解决的，不加插件。
- 能用 2 键解决的，不用 3 键。
- 缺少依赖时给出明确提示，而不是静默失败。
- 所有重要文件进 git，迁移只依赖 `~/.vim` 仓库。

慢慢练，先把 `cgn`、`Ctrl-O`、`Ctrl-W p`、`Space j` 用熟，再学宏和 `:g` 批量操作。
