# >>> project_box (Activators — gerado por Project_box_cli Add — NÃO editar; regenerado a cada registro) >>>
Project_box_cli() {
    local _cfg="${XDG_CONFIG_HOME:-$HOME/.config}"
    local _act="$_cfg/Project_box_cli/Resources/User_config/Activators.sh"
    if [ "$1" = "Add" ] || [ "$1" = "Remove" ]; then
        command Project_box_cli "$@"
        local _exit=$?
        [ -f "$_act" ] && source "$_act"
        return $_exit
    fi
    local proj="$1" sub="$2" mode="${3:-}" venv="" _lbl=""
    case "$proj/$sub/$mode" in
{{CASE_BLOCK}}
        *) command Project_box_cli "$@"; return ;;
    esac
    if [ -f "$venv/bin/activate" ]; then
        source "$venv/bin/activate"
        _env_name="$(basename "$venv")"
        _py_dir="$(dirname "$venv")"
        _os_dir="$(basename "$(dirname "$_py_dir")")"
        [ "$_os_dir" = "Windows" ] && _os_icon="🟦" || _os_icon="🐧"
        echo "💻 $_lbl [$_env_name]"
        echo "📁 Languages 🐍 Python ${_os_icon} ${_os_dir} 📝 ${_env_name}"
        echo ""
    else
        echo "❌ venv não encontrada: $venv"
        echo "   Rode antes: command Project_box_cli $proj Build_python_local"
    fi
}
# <<< project_box <<<
