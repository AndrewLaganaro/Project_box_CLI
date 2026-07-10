# >>> project_box (Terminal — estático, gerado por Project_box_cli Add — NÃO editar manualmente) >>>

_project_box_projects() {
    local _cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
    local _reg="$_cfg/Project_box_cli/Resources/User_config/project_lookup.json"
    [ -f "$_reg" ] && python3 -c "import json,sys; d=json.load(open(sys.argv[1])); print(' '.join(d.get('Projects',{}).keys()))" "$_reg" 2>/dev/null
}

_project_box_bash() {
    local _p; _p="$(_project_box_projects)"
    local _sub="Build_python_local Build_python_robot Build_docker Launch_docker Clean_experiments Server_local Server_robot Build_data Engage_hyperdrive Python Add_help Config Help"
    local _top="Help List Status Add Init Remove $_p"
    local cur="${COMP_WORDS[COMP_CWORD]}" w1="${COMP_WORDS[1]}" w2="${COMP_WORDS[2]}"
    COMPREPLY=()
    case $COMP_CWORD in
        1) COMPREPLY=($(compgen -W "$_top" -- "$cur")) ;;
        2) case "$w1" in
               Add)    COMPREPLY=($(compgen -W "--repos" -- "$cur")) ;;
               Init)   COMPREPLY=($(compgen -W "Repo --path" -- "$cur")) ;;
               Remove) COMPREPLY=($(compgen -W "$_p" -- "$cur")) ;;
               *)      COMPREPLY=($(compgen -W "$_sub" -- "$cur")) ;;
           esac ;;
        3) case "$w2" in
               Python)   COMPREPLY=($(compgen -W "App Snap List --down --help" -- "$cur")) ;;
               Add_help) COMPREPLY=($(compgen -W "--type --file" -- "$cur")) ;;
               Config)   COMPREPLY=($(compgen -W "--set --unset --help" -- "$cur")) ;;
               Repo)     COMPREPLY=($(compgen -W "--repo --path --name --setup" -- "$cur")) ;;
           esac ;;
    esac
}
[ -n "$BASH_VERSION" ] && complete -F _project_box_bash Project_box_cli

_project_box_zsh() {
    local _p; _p="$(_project_box_projects)"
    local -a _projects=(${=_p})
    local -a _sub=(Build_python_local Build_python_robot Build_docker Launch_docker Clean_experiments Server_local Server_robot Build_data Engage_hyperdrive Python Add_help Config Help)
    local -a _top=(Help List Status Add Init Remove ${_projects[@]})
    case $CURRENT in
        2) compadd -- ${_top[@]} ;;
        3) case "${words[2]}" in
               Add)    compadd -- --repos ;;
               Init)   compadd -- Repo --path ;;
               Remove) compadd -- ${_projects[@]} ;;
               *)      compadd -- ${_sub[@]} ;;
           esac ;;
        4) case "${words[3]}" in
               Python)   compadd -- App Snap List --down --help ;;
               Add_help) compadd -- --type --file ;;
               Config)   compadd -- --set --unset --help ;;
               Repo)     compadd -- --repo --path --name --setup ;;
               *)        _message 'no more arguments' ;;
           esac ;;
        *) _message 'no more arguments' ;;
    esac
}
if [ -n "$ZSH_VERSION" ]; then
    (( ${+functions[compdef]} )) || { autoload -Uz compinit; compinit -C; }
    zmodload zsh/complist
    compdef _project_box_zsh Project_box_cli
    zstyle ':completion:*' menu select
    zstyle ':completion:*:*:Project_box_cli:*' completer _complete
    zstyle ':completion:*:*:Project_box_cli:*' file-patterns ''
fi

Project_box_cli() {
    local _cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
    local _act="$_cfg/Project_box_cli/Resources/User_config/Activators.sh"
    if [ "$1" = "Add" ] || [ "$1" = "Remove" ]; then
        command Project_box_cli "$@"
        local _exit=$?
        [ -f "$_act" ] && source "$_act"
        return $_exit
    fi
    command Project_box_cli "$@"
}

# <<< project_box <<<
