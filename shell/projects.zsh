# ======================================================
# 项目脚手架：newc / newcpp
# 随 ~/.vim 仓库迁移；模板位于 ~/.vim/templates
# ======================================================

# 创建 C 项目
newc() {
    local name="$1"
    local tpl="$HOME/.vim/templates/c"
    [[ -d "$tpl" ]] || tpl="$HOME/.config/c-template"

    if [[ -z "$name" ]]; then
        echo "用法: newc 项目名"
        return 1
    fi

    if [[ -e "$name" ]]; then
        echo "目录已存在: $name"
        return 1
    fi

    if [[ ! -d "$tpl" ]]; then
        echo "模板不存在: $tpl"
        echo "  Arch/Termux 迁移时请确认仓库里有 templates/c"
        return 1
    fi

    if ! command -v make >/dev/null 2>&1; then
        echo "✘ newc 需要 make"
        echo "  Arch:   sudo pacman -S make"
        echo "  Termux: pkg install make"
        return 1
    fi
    if ! command -v gcc >/dev/null 2>&1 && ! command -v clang >/dev/null 2>&1; then
        echo "✘ newc 需要一个 C 编译器（gcc 或 clang）"
        echo "  Arch:   sudo pacman -S gcc    # 或 clang"
        echo "  Termux: pkg install clang     # Termux 通常没有 gcc"
        return 1
    fi

    mkdir -p "$name"
    cp -a "$tpl/." "$name/"
    cd "$name" || return 1

    # 立即生成 compile_commands.json，clangd 打开就能用
    if command -v bear >/dev/null 2>&1; then
        local log; log="$(mktemp)"
        if make compdb >"$log" 2>&1; then
            echo "✔ clangd 索引已生成"
        else
            echo "⚠ make compdb 失败，clangd 可能没有索引。最后几行："
            tail -n 5 "$log"
        fi
        rm -f "$log"
    else
        echo "⚠ 未安装 bear，跳过 compile_commands.json（clangd 索引会不完整）"
        echo "  Arch:   sudo pacman -S bear"
        echo "  Termux: bear 可能不可用，可先不管"
    fi
    echo "已创建项目: $(pwd)"
}

# 创建现代 C++ 模块项目
newcpp() {
    local name="$1" std="${2:-23}"
    local tpl="$HOME/.vim/templates/cpp"
    [[ -d "$tpl" ]] || tpl="$HOME/.config/cpp-template"

    if [[ -z "$name" ]]; then echo "用法: newcpp 项目名 [标准 23|26]"; return 1; fi
    if [[ -e "$name" ]]; then echo "目录已存在: $name"; return 1; fi
    if [[ ! -d "$tpl" ]]; then
        echo "模板缺失: $tpl"
        echo "  Arch/Termux 迁移时请确认仓库里有 templates/cpp"
        return 1
    fi

    local missing=() c
    for c in make cmake ninja clang++; do
        command -v "$c" >/dev/null 2>&1 || missing+=("$c")
    done
    if (( ${#missing[@]} )); then
        echo "✘ newcpp 缺少: ${missing[*]}"
        echo "  Arch:   sudo pacman -S make cmake ninja clang"
        echo "  Termux: pkg install make cmake ninja clang"
        echo "  提示: C++ 模块 / import std 需要 clang++"
        return 1
    fi

    mkdir -p "$name" && cp -a "$tpl/." "$name/" || return 1
    cd "$name" || return 1
    if [[ "$std" == "26" ]]; then
        sed -i 's/set(CMAKE_CXX_STANDARD 23)/set(CMAKE_CXX_STANDARD 26)/' CMakeLists.txt
        sed -i 's/-std=c++23/-std=c++26/' .clangd
        echo "  ⚠ C++26 为 Draft 标准，特性随 Clang 版本不全"
    fi
    # 先生成 compdb；再完整构建一次，把 std 模块 BMI/modmap 准备好，
    # 这样 clangd 的 import std 首次打开就不会报 module not found
    local log; log="$(mktemp)"
    if ! make compdb >"$log" 2>&1; then
        echo "⚠ CMake 配置失败，最后几行："
        tail -n 10 "$log"
        rm -f "$log"
        return 1
    fi
    rm -f "$log"
    echo "  首次构建 std 模块，请稍等..."
    if make -s build; then
        echo "✔ C++${std} 项目就绪: $(pwd)"
    else
        echo "⚠ 初始构建失败，请查看上面的编译错误"
    fi
    echo "  <leader>m 编译 | <leader>r 运行 | <leader>d 调试 | <leader>a 头源/模块互跳"
}

# 创建 Python 项目（uv）
newpy() {
    local name="$1"
    if [[ -z "$name" ]]; then
        echo "用法: newpy 项目名"
        return 1
    fi
    if [[ -e "$name" ]]; then
        echo "目录已存在: $name"
        return 1
    fi
    if ! command -v uv >/dev/null 2>&1; then
        echo "✘ newpy 需要 uv"
        echo "  Arch:   sudo pacman -S uv"
        echo "  Termux: pkg install uv   # 若仓库没有，可用 pip install uv"
        return 1
    fi
    uv init --app --no-package --vcs git "$name" || return 1
    cd "$name" || return 1
    uv venv >/dev/null 2>&1 || true
    echo "✔ Python 项目就绪: $(pwd)"
    echo "  uv add <包> | uv run python main.py"
    echo "  Space r 运行 | Space d pdb | Space F 格式化 | Space l lint"
}

# Xidian Python OJ TUI
poj() {
    local launcher="$HOME/.vim/shell/poj"
    if [[ -x "$launcher" ]]; then
        "$launcher" "$@"
        return
    fi
    local script="$HOME/.vim/shell/poj.py"
    if [[ ! -f "$script" ]]; then
        echo "✘ 找不到: $script"
        return 1
    fi
    python3 "$script" "$@"
}

# POJ 验证码网页查看器（平板 Termux 用）
captcha() {
    local viewer="$HOME/Documents/Others/materia/captcha_viewer.py"
    if [[ ! -f "$viewer" ]]; then
        echo "✘ 找不到: $viewer"
        return 1
    fi
    python3 "$viewer" "$@"
}
