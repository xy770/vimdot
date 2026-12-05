#!/usr/bin/env bash
# 更新 vimdot：git pull + 重新执行安装脚本
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
git pull --ff-only
./install.sh
