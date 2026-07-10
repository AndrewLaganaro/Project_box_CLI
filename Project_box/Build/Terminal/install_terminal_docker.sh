#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "🔧 Instalando oh-my-posh..."
THEME="$SCRIPT_DIR/Terminal_Theme.json" bash "$SCRIPT_DIR/install_ohmyposh.sh"

echo "✅ Terminal configurado para $(whoami)!"
