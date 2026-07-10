#!/bin/bash

if command -v zsh &>/dev/null; then
    echo "    zsh já instalado — pulando."
else
    echo "    Instalando zsh..."
    sudo apt-get install -y zsh
    echo "    zsh instalado."
fi

# Define zsh como shell padrão se ainda não for
if [ "$SHELL" != "$(command -v zsh)" ]; then
    echo "    Definindo zsh como shell padrão..."
    chsh -s "$(command -v zsh)"
    echo "    Shell padrão alterado para zsh. Reinicie o terminal para aplicar."
else
    echo "    zsh já é o shell padrão — pulando."
fi
