#!/bin/bash

THEME="${THEME:-$(cd "$(dirname "$0")" && pwd)/Terminal_Theme.json}"

# Copia o tema para local persistente — Build/Terminal é removido após o install
THEME_DEST="$HOME/.config/oh-my-posh/Terminal_Theme.json"
mkdir -p "$HOME/.config/oh-my-posh"
cp "$THEME" "$THEME_DEST"

if command -v oh-my-posh &>/dev/null; then
    echo "    oh-my-posh já instalado — pulando."
else
    echo "    Instalando oh-my-posh..."
    mkdir -p "$HOME/.local/bin"
    curl -s https://ohmyposh.dev/install.sh | bash -s -- -d "$HOME/.local/bin" -t "$HOME/.local/share/oh-my-posh/themes"
    echo "    oh-my-posh instalado."
fi

export PATH="$HOME/.local/bin:$PATH"

# Adiciona inicialização no .bashrc se ainda não estiver lá
INIT_BASH="eval \"\$(oh-my-posh init bash --config $THEME_DEST)\""
if ! grep -qF "oh-my-posh init bash" ~/.bashrc 2>/dev/null; then
    echo "" >> ~/.bashrc
    echo "export PATH=\"\$HOME/.local/bin:\$PATH\"" >> ~/.bashrc
    echo "# oh-my-posh" >> ~/.bashrc
    echo "$INIT_BASH" >> ~/.bashrc
    echo "    oh-my-posh adicionado ao .bashrc."
else
    echo "    oh-my-posh já configurado no .bashrc — pulando."
fi

# Adiciona inicialização no .zshrc se ainda não estiver lá
INIT_ZSH="eval \"\$(oh-my-posh init zsh --config $THEME_DEST)\""
if [ -f ~/.zshrc ] || command -v zsh &>/dev/null; then
    if ! grep -qF "oh-my-posh init zsh" ~/.zshrc 2>/dev/null; then
        echo "" >> ~/.zshrc
        echo "export PATH=\"\$HOME/.local/bin:\$PATH\"" >> ~/.zshrc
        echo "# oh-my-posh" >> ~/.zshrc
        echo "$INIT_ZSH" >> ~/.zshrc
        echo "    oh-my-posh adicionado ao .zshrc."
    else
        echo "    oh-my-posh já configurado no .zshrc — pulando."
    fi
fi
