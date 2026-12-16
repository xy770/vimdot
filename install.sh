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

# ---------- poj 启动器 ----------
if [ -f "$REPO_DIR/shell/poj" ]; then
  chmod +x "$REPO_DIR/shell/poj" 2>/dev/null || true
  mkdir -p "$HOME/.local/bin"
  ln -sfn "$REPO_DIR/shell/poj" "$HOME/.local/bin/poj"
  say "✔ poj -> ~/.local/bin/poj"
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
has man || missing+=("man")

if [ "${#missing[@]}" -gt 0 ]; then
  warn "以下可选依赖未安装，对应功能会降级："
  printf '   - %s\n' "${missing[@]}"
  say ""
  if is_termux; then
    say "Termux 安装建议："
    say "  pkg install vim git nodejs clang gdb make cmake ninja python"
    say "  说明：Termux 通常没有 gcc，C 模板会自动改用 clang；"
    say "        bear 在 Termux 上可能不可用，C 项目只是少了 compile_commands.json。"
  else
    say "Arch 安装建议："
    say "  sudo pacman -S --needed vim git nodejs npm clang clang-tools gdb make cmake ninja bear python"
  fi
  say ""
  say "Python 额外建议："
  say "  uv:  Arch: sudo pacman -S uv | Termux: pkg install uv"
  say "  ruff: uv tool install ruff"
  say "        （coc-pyright 会随 Vim 插件安装；LSP 需要 node）"
  say ""
  say "终端验证码：kitty/WezTerm/Ghostty 直接走图形协议；"
  say "            其他终端可选装 chafa / timg / viu。"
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

# ---------- Python OJ（poj）工作区 ----------
POJ="$REPO_DIR/shell/poj.py"
if [ -f "$POJ" ]; then
  say ""
  say "Python OJ（poj）工作区"
  say "  用于保存每道题的 main.py / problem.md / .poj.json"
  default_root="$HOME/Documents/Python/python_oj"
  remote="${POJ_REMOTE:-git@github.com:xy770/python_oj.git}"
  root="$default_root"

  if [ -t 0 ] && [ -t 1 ]; then
    printf "  保存目录 [%s]: " "$default_root"
    read -r input_root
    [ -n "$input_root" ] && root="$input_root"
  fi

  case "$root" in
    "~") root="$HOME" ;;
    "~/"*) root="$HOME/${root#\~/}" ;;
  esac
  case "$root" in
    /*) ;;
    *) root="$PWD/$root" ;;
  esac

  if [ -d "$root/.git" ]; then
    if has git; then
      current_remote="$(git -C "$root" remote get-url origin 2>/dev/null || true)"
      if [ -z "$current_remote" ]; then
        git -C "$root" remote add origin "$remote" || true
      elif [ "$current_remote" != "$remote" ]; then
        warn "origin 是 $current_remote，不是 $remote；保留原 remote"
      fi
      say "  git pull $root"
      if ! git -C "$root" pull --ff-only; then
        if ! git -C "$root" pull --ff-only origin main; then
          warn "git pull 失败；请先处理 $root 的本地改动/分支"
        fi
      fi
    else
      warn "没有 git，无法 pull $root"
    fi
  elif [ -d "$root" ] && [ -z "$(ls -A "$root" 2>/dev/null)" ]; then
    rmdir "$root" 2>/dev/null || true
    if has git; then
      mkdir -p "$(dirname "$root")"
      say "  git clone $remote -> $root"
      git clone "$remote" "$root" || warn "clone 失败；之后可手动 clone 到 $root"
    else
      warn "没有 git，无法自动 clone 到 $root"
    fi
  elif [ -d "$root" ]; then
    warn "$root 已存在但不是 git 仓库；不会自动 clone"
    if [ -t 0 ] && [ -t 1 ]; then
      printf "  仍然使用这个目录？[y/N] "
      read -r ans
      case "$ans" in
        y|Y) ;;
        *) warn "已保留原目录；poj 仍会使用 $root（没有自动 git push）" ;;
      esac
    fi
  else
    if has git; then
      mkdir -p "$(dirname "$root")"
      say "  git clone $remote -> $root"
      git clone "$remote" "$root" || warn "clone 失败；之后可手动 clone 到 $root"
    else
      warn "没有 git，无法自动 clone 到 $root"
    fi
  fi

  mkdir -p "$HOME/.config/poj"
  printf '%s\n' "$root" > "$HOME/.config/poj/root"
  say "  ✔ poj 工作区: $root"

  # 登录引导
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
say "  手册：~/.vim/docs/vim-manual.md"
say "  平板看验证码：captcha --open"
