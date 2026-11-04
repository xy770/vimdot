#!/usr/bin/env bash
set -euo pipefail
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -e "$HOME/.vimrc" ] && [ ! -L "$HOME/.vimrc" ]; then
  mv "$HOME/.vimrc" "$HOME/.vimrc.bak.$(date +%s)"
fi
ln -sfn "$REPO_DIR/vimrc" "$HOME/.vimrc"

vim +PlugInstall +qall
