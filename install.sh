#!/usr/bin/env bash
# vimdot 安装 / 迁移脚本
# 设计目标：Arch Linux 与 Termux 都能跑；缺少可选依赖时只警告，不中断
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

say()  { printf '%s\n' "$*"; }
warn() { printf '⚠ %s\n' "$*"; }
die()  { printf '✘ %s\n' "$*" >&2; exit 1; }
has()  { command -v "$1" >/dev/null 2>&1; }

is_termux() {
  [ -n "${TERMUX_VERSION:-}" ] || [ -d /data/data/com.termux ]
}

# ---------- 必需：vim ----------
has vim || die "需要 vim。Arch: sudo pacman -S vim | Termux: pkg install vim"

# ---------- 让 ~/.vim 指向仓库（支持 clone 到任意目录） ----------
if [ "$REPO_DIR" != "$HOME/.vim" ]; then
  if [ -e "$HOME/.vim" ] && [ ! -L "$HOME/.vim" ]; then
    backup="$HOME/.vim.bak.$(date +%s)"
    warn "~/.vim 已存在，备份到 $backup"
    mv "$HOME/.vim" "$backup"
  fi
  ln -sfn "$REPO_DIR" "$HOME/.vim"
  say "✔ ~/.vim -> $REPO_DIR"
fi

# ---------- vimrc 软链接 ----------
if [ -e "$HOME/.vimrc" ] && [ ! -L "$HOME/.vimrc" ]; then
  backup="$HOME/.vimrc.bak.$(date +%s)"
  warn "~/.vimrc 已存在，备份到 $backup"
  mv "$HOME/.vimrc" "$backup"
fi
ln -sfn "$REPO_DIR/vimrc" "$HOME/.vimrc"
say "✔ ~/.vimrc -> $REPO_DIR/vimrc"

# ---------- 项目模板：仓库内为唯一来源，兼容旧 ~/.config 路径 ----------
mkdir -p "$HOME/.config"
for pair in c:c-template cpp:cpp-template; do
  src="$REPO_DIR/templates/${pair%%:*}"
  dst="$HOME/.config/${pair##*:}"
  [ -d "$src" ] || continue
  if [ -L "$dst" ]; then
    ln -sfn "$src" "$dst"
    say "✔ $dst -> $src"
  elif [ -d "$dst" ]; then
    warn "$dst 已存在且不是软链，保留原样；仓库模板在 $src"
  else
    ln -sfn "$src" "$dst"
    say "✔ $dst -> $src"
  fi
done

# ---------- 让 zsh 加载 newc / newcpp / poj（可重复执行） ----------
if [ -f "$HOME/.zshrc" ] && ! grep -q 'shell/projects.zsh' "$HOME/.zshrc"; then
  cat >> "$HOME/.zshrc" <<'EOF'

# 项目脚手架 / Python OJ（随 ~/.vim 仓库迁移）
if [ -f "$HOME/.vim/shell/projects.zsh" ]; then
    source "$HOME/.vim/shell/projects.zsh"
fi
EOF
  say "✔ 已把 newc / newcpp / poj 加载语句写入 ~/.zshrc"
fi

# ---------- vim-plug（仓库里已带，缺失时尝试下载） ----------
if [ ! -f "$REPO_DIR/autoload/plug.vim" ]; then
  warn "缺少 vim-plug，尝试下载..."
  mkdir -p "$REPO_DIR/autoload"
  if has curl; then
    curl -fLo "$REPO_DIR/autoload/plug.vim" --create-dirs \
      https://raw.githubusercontent.com/junegunn/vim-plug/master/plug.vim \
      || warn "vim-plug 下载失败，基础 Vim 仍可使用"
  else
    warn "没有 curl，跳过 vim-plug 下载；基础 Vim 仍可使用"
  fi
fi

# ---------- 可选依赖检查 ----------
missing=()
for c in node clangd gdb make; do
  has "$c" || missing+=("$c")
done
has gcc || has clang || missing+=("gcc/clang")
has cmake || missing+=("cmake")
has ninja || missing+=("ninja")
has bear  || missing+=("bear")
has python3 || missing+=("python3")
has uv || missing+=("uv")
has ruff || missing+=("ruff")
has fzf || missing+=("fzf")
has chafa || missing+=("chafa")
has img2txt || missing+=("img2txt")
has imv || has xdg-open || missing+=("imv/xdg-open")
has man || missing+=("man")

if [ "${#missing[@]}" -gt 0 ]; then
  warn "以下可选依赖未安装，对应功能会降级："
  printf '   - %s\n' "${missing[@]}"
  say ""
  if is_termux; then
    say "Termux 安装建议："
    say "  pkg install vim git nodejs clang gdb make cmake ninja python fzf chafa"
    say "  说明：Termux 通常没有 gcc，C 模板会自动改用 clang；"
    say "        bear 在 Termux 上可能不可用，C 项目只是少了 compile_commands.json。"
  else
    say "Arch 安装建议："
    say "  sudo pacman -S --needed vim git nodejs npm clang clang-tools gdb make cmake ninja bear python fzf chafa"
  fi
  say ""
  say "Python 额外建议："
  say "  uv:  Arch: sudo pacman -S uv | Termux: pkg install uv"
  say "  ruff: uv tool install ruff"
  say "        （coc-pyright 会随 Vim 插件安装；LSP 需要 node）"
  say ""
fi

# ---------- 安装 / 更新插件 ----------
if [ -f "$REPO_DIR/autoload/plug.vim" ]; then
  say "安装 / 更新 Vim 插件（需要网络；coc.nvim 需要 node）..."
  if vim +PlugInstall +qall; then
    say "✔ 插件安装完成"
  else
    warn "插件安装失败；Vim 仍可启动，coc/LSP 功能会降级"
  fi
fi

# ---------- Python OJ（poj）登录引导 ----------
POJ="$REPO_DIR/shell/poj.py"
if [ -f "$POJ" ]; then
  say ""
  say "Python OJ（poj）"
  say "  命令：poj            # TUI"
  say "        poj login      # 登录（密码只换 cookie，不保存）"
  say "        Space u        # Vim 里提交当前 .py"
  if [ -f "$HOME/.cache/poj/user.txt" ]; then
    say "  已检测到 OJ 用户：$(cat "$HOME/.cache/poj/user.txt")"
  elif [ -t 0 ] && [ -t 1 ] && has python3; then
    printf "  现在登录 Python OJ？[y/N] "
    read -r ans
    case "$ans" in
      y|Y)
        python3 "$POJ" login || warn "登录失败；之后可运行 poj login"
        ;;
      *)
        say "  稍后运行：poj login"
        ;;
    esac
  else
    say "  首次使用请运行：poj login"
  fi
fi

say ""
say "✔ 安装完成。打开 Vim 后运行 :VimDoctor 查看完整自检。"
say "  手册：~/Documents/Others/vim-manual.md"
