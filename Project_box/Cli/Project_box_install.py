from Project_box.Terminal.Caller import Pull
from Project_box.Terminal.Entrypoint import run_trigger
import os
import json
import shlex
import shutil
import platform
import subprocess
import tomllib
import argparse



class ProjectBoxInstaller:

    _LEGACY_PATHS = [
        os.path.join(os.path.expanduser("~"), ".config", "project_box", "activators.sh"),
        os.path.join(os.path.expanduser("~"), ".config", "project_box", "activators.ps1"),
        os.path.join(os.path.expanduser("~"), ".config", "project_box", "project_lookup.json"),
        os.path.join(os.path.expanduser("~"), ".config", "Project_box_cli", "Resources", "User_config", "activators.sh"),
    ]

    def __init__(self):

        self.Repos = None
        _cfg = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))
        self.Registry_file = os.path.join(_cfg, "Project_box_cli", "Resources", "User_config", "project_lookup.json")


    def run(self, args=None):

        self._parse_args(args)

        Registry = self._load_registry()
        Projects = Registry.setdefault("Projects", {})

        for Repo in self.Repos:

            self._register(Repo, Projects)

        self._save_registry(Registry)
        self._sync_activators(Projects)
        self._summary(Projects)


    def _parse_args(self, args=None):

        Cli_call = argparse.ArgumentParser(description = "Registra projetos no Project_box (lê [Project].Name de cada Project.toml).")

        Cli_call.add_argument("--repos", required = True, help = 'Um path: --repos "/raiz"  |  Múltiplos: --repos \'["raizA", "raizB"]\'')

        Raw = Cli_call.parse_args(args).repos.strip()

        if Raw.startswith("[") and Raw.endswith("]"):

            try:

                self.Repos = json.loads(Raw)

            except json.JSONDecodeError as e:

                print(f"❌ Formato de lista inválido: {e}")

                exit(1)

        else:

            self.Repos = [Raw]


    def _register(self, repo, projects):

        Root = os.path.abspath(repo)
        Toml_path = os.path.join(Root, "Project.toml")

        if not os.path.isfile(Toml_path):

            print(f"❌ Project.toml não encontrado em '{Root}' — registro abortado.")

            exit(1)

        Name = self._read_project_name(Toml_path)

        if not Name:

            print(f"❌ [Project].Name ausente em {Toml_path} — registro abortado.")

            exit(1)

        Existing = projects.get(Name)

        if Existing is not None and os.path.abspath(Existing) != Root:

            print(f"❌ Nome duplicado '{Name}': já registrado em '{Existing}', recusando '{Root}'.")
            print("   Renomeie [Project].Name no Project.toml ou remova o registro antigo.")

            exit(1)

        projects[Name] = Root

        print(f"📇 Registrado: {Name} -> {Root}")


    def _read_project_name(self, toml_path):

        with open(toml_path, "rb") as handle:

            Data = tomllib.load(handle)

        return Data.get("Project", {}).get("Name")


    def _load_registry(self):

        if os.path.isfile(self.Registry_file):

            with open(self.Registry_file, "r", encoding = "utf-8") as handle:

                return json.load(handle)

        _template = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Resources", "Install", "Configs", "Project_lookup.json"))

        if os.path.isfile(_template):

            with open(_template, "r", encoding = "utf-8") as handle:

                data = json.load(handle)

            if not data.get("Projects"):

                return data

            print("⚠️  Project_lookup.json no source não está vazio — ignorando template, iniciando do zero.")

        return {"Projects": {}}


    def _save_registry(self, registry):

        os.makedirs(os.path.dirname(self.Registry_file), exist_ok = True)

        with open(self.Registry_file, "w", encoding = "utf-8") as handle:

            json.dump(registry, handle, indent = 4, ensure_ascii = False)
            handle.write("\n")


    def _summary(self, projects):

        print("")
        print(f"✅ Registry atualizado ({len(projects)} projeto(s)): {', '.join(projects) or '(nenhum)'}")


    # ── Activators: gera a função de shell que ativa/desativa as venvs na MESMA janela ──

    def _activators_path(self):

        if platform.system() == "Windows":

            Base = os.environ.get("APPDATA", os.path.expanduser("~"))

            return os.path.join(Base, "Project_box_cli", "Resources", "User_config", "activators.ps1")

        Base = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))

        return os.path.join(Base, "Project_box_cli", "Resources", "User_config", "Activators.sh")


    def _terminal_path(self):

        Base = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))

        return os.path.join(Base, "Project_box_cli", "Resources", "User_config", "Terminal.sh")


    def _resource(self, name):

        return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Resources", "Install", "Scripts", name))


    def _resolve_envs(self, projects):

        Os_subdir = "Windows" if platform.system() == "Windows" else "Linux"
        Entries   = []

        for Name, Root in projects.items():

            # Layout: Code/<repo>/ e Languages/ são sempre irmãos em Project/ — 2 níveis acima do Root
            # (igual em Docker e local desde que Application_Home = /Project/Code/<repo>)
            Languages = os.path.join(Root, "..", "..", "Languages")

            Python_root = os.path.join(Languages, Os_subdir, "Python")

            App_env  = os.path.normpath(os.path.join(Python_root, f"{Name}_env"))
            Snap_env = os.path.normpath(os.path.join(Python_root, "Snap"))

            Entries.append((Name, App_env, Snap_env))

        return Entries


    def _binary_path(self):

        Found = shutil.which("Project_box_cli")

        if Found:

            return Found

        Name = "Project_box_cli.exe" if platform.system() == "Windows" else "Project_box_cli"

        return os.path.join(os.path.expanduser("~"), ".local", "bin", Name)


    def _bin_dir(self):

        return os.path.dirname(self._binary_path())


    def _sync_activators(self, projects):

        Entries = self._resolve_envs(projects)

        if platform.system() == "Windows":

            Path = self._activators_path()

            os.makedirs(os.path.dirname(Path), exist_ok = True)

            with open(Path, "w", encoding = "utf-8") as handle:

                handle.write(self._render_windows(Entries))

            print(f"🐍 Activators gerados em {Path}")

            self._cleanup_legacy(Path)
            self._ensure_rc_sourceline(Path)

        else:

            Term_path = self._terminal_path()
            Act_path  = self._activators_path()

            os.makedirs(os.path.dirname(Act_path), exist_ok = True)

            with open(Term_path, "w", encoding = "utf-8") as handle:

                handle.write(self._render_terminal())

            print(f"🖥️  Terminal shell escrito em {Term_path}")

            with open(Act_path, "w", encoding = "utf-8") as handle:

                handle.write(self._render_activators(Entries))

            print(f"🐍 Activators gerados em {Act_path}")

            self._cleanup_legacy(Term_path, Act_path)
            self._ensure_rc_sourceline(Term_path, Act_path)


    def _cleanup_legacy(self, *new_paths):

        new_normalized = {os.path.normpath(p) for p in new_paths}

        for legacy in self._LEGACY_PATHS:

            if os.path.normpath(legacy) not in new_normalized and os.path.isfile(legacy):

                os.remove(legacy)

                print(f"🗑️  Removido arquivo legado: {legacy}")


    def _render_terminal(self):

        with open(self._resource("Terminal.sh"), "r", encoding = "utf-8") as handle:

            return handle.read()


    def _render_activators(self, entries):

        Cases = []

        for Name, App_env, Snap_env in entries:

            q = shlex.quote
            Cases.append(f"        {q(f'{Name}/Python/App')})  venv={q(App_env)}; _lbl='Ambiente de Aplicação' ;;")
            Cases.append(f"        {q(f'{Name}/Python/Snap')}) venv={q(Snap_env)}; _lbl='Ambiente Pré-Build' ;;")
            Cases.append(f"        {q(f'{Name}/Python/--docker')}|{q(f'{Name}/Python/List')}) command Project_box_cli \"$@\"; return ;;")
            Cases.append(f"        {q(f'{Name}/Python/--down')}|{q(f'{Name}/Python/down')}) deactivate 2>/dev/null || echo \"ℹ️  Nenhum ambiente ativo neste shell.\"; return ;;")
            Cases.append(f"        {q(f'{Name}/Python')}|{q(f'{Name}/Python/')}) return ;;")

        Case_block = "\n".join(Cases) if Cases else "        # (nenhum projeto registrado)"

        with open(self._resource("Activators.sh"), "r", encoding = "utf-8") as handle:

            template = handle.read()

        return template.replace("{{CASE_BLOCK}}", Case_block)


    def _render_windows(self, entries):

        Cases = []

        for Name, App_env, Snap_env in entries:

            Cases.append(f"        '{Name}/Python/App'      {{ $venv = '{App_env}'; $lbl = 'Ambiente de Aplicação' }}")
            Cases.append(f"        '{Name}/Python/Snap'     {{ $venv = '{Snap_env}'; $lbl = 'Ambiente Pré-Build' }}")
            Cases.append(f"        '{Name}/Python/--docker' {{ & (Get-Command Project_box_cli -CommandType Application).Source @args; return }}")
            Cases.append(f"        '{Name}/Python/List'     {{ & (Get-Command Project_box_cli -CommandType Application).Source @args; return }}")
            Cases.append(f"        '{Name}/Python/--down'   {{ if (Get-Command deactivate -ErrorAction SilentlyContinue) {{ deactivate }} else {{ Write-Host 'ℹ️  Nenhum ambiente ativo neste shell.' }}; return }}")
            Cases.append(f"        '{Name}/Python'          {{ return }}")
            Cases.append(f"        '{Name}/Python/'         {{ return }}")

        Case_block = "\n".join(Cases) if Cases else "        # (nenhum projeto registrado)"

        return (
            "# >>> project_box (gerado por Project_box_cli Add — NÃO editar) >>>\n"
            "function Project_box_cli {\n"
            "    param([string]$proj, [string]$sub, [string]$mode = '')\n"
            "    $venv = $null; $lbl = ''\n"
            "    switch (\"$proj/$sub/$mode\") {\n"
            f"{Case_block}\n"
            "        default { & (Get-Command Project_box_cli -CommandType Application).Source @args; return }\n"
            "    }\n"
            "    $act = Join-Path $venv 'Scripts\\Activate.ps1'\n"
            "    if (Test-Path $act) {\n"
            "        & $act\n"
            "        $env_name = Split-Path $venv -Leaf\n"
            "        $py_dir   = Split-Path $venv -Parent\n"
            "        $os_dir   = Split-Path (Split-Path $py_dir -Parent) -Leaf\n"
            "        $os_icon  = if ($os_dir -eq 'Windows') { '🟦' } else { '🐧' }\n"
            "        Write-Host \"💻 $lbl [$env_name]\"\n"
            "        Write-Host \"📁 Languages 🐍 Python $($os_icon) $($os_dir) 📝 $($env_name)\"\n"
            "        Write-Host ''\n"
            "    } else {\n"
            "        Write-Host \"❌ venv não encontrada: $venv\"\n"
            "    }\n"
            "}\n"
            "\n"
            "Register-ArgumentCompleter -Native -CommandName Project_box_cli -ScriptBlock {\n"
            "    param($wordToComplete, $commandAst, $cursorPosition)\n"
            "    $words = $commandAst.CommandElements\n"
            "    $count = $words.Count\n"
            "    $reg = Join-Path $env:APPDATA 'Project_box_cli\\Resources\\User_config\\project_lookup.json'\n"
            "    $projects = @()\n"
            "    if (Test-Path $reg) {\n"
            "        try { $projects = (Get-Content $reg -Raw | ConvertFrom-Json).Projects.PSObject.Properties.Name } catch {}\n"
            "    }\n"
            "    $sub = @('Build_python_local','Build_python_robot','Build_docker','Launch_docker','Clean_experiments','Server_local','Server_robot','Build_data','Engage_hyperdrive','Python','Add_help','Config','Help')\n"
            "    $top = @('Help','List','Add','Init','Remove') + $projects\n"
            "    $candidates = @()\n"
            "    if     ($count -eq 1) { $candidates = $top }\n"
            "    elseif ($count -eq 2) {\n"
            "        switch ($words[1].Value) {\n"
            "            'Add'    { $candidates = @('--repos') }\n"
            "            'Init'   { $candidates = @('Repo','--path') }\n"
            "            'Remove' { $candidates = $projects }\n"
            "            default  { $candidates = $sub }\n"
            "        }\n"
            "    } elseif ($count -eq 3 -and $words[2].Value -eq 'Python') {\n"
            "        $candidates = @('App','Snap','List','--down','--help')\n"
            "    } elseif ($count -eq 3 -and $words[1].Value -eq 'Init' -and $words[2].Value -eq 'Repo') {\n"
            "        $candidates = @('--repo','--path','--name','--setup')\n"
            "    }\n"
            "    $candidates | Where-Object { $_ -like \"$wordToComplete*\" } | ForEach-Object {\n"
            "        [System.Management.Automation.CompletionResult]::new($_, $_, 'ParameterValue', $_)\n"
            "    }\n"
            "}\n"
            "# <<< project_box <<<\n"
        )


    def _ensure_rc_sourceline(self, terminal_path, activators_path = None):

        Begin = "# >>> project_box source >>>"
        End   = "# <<< project_box source <<<"

        if platform.system() == "Windows":

            try:

                Rc = subprocess.check_output(["powershell", "-command", "$PROFILE"], text = True).strip()

            except Exception:

                print("⚠️  Não consegui resolver $PROFILE — pulei a auto-inserção no PowerShell.")

                return

            Source_line = f'. "{terminal_path}"'

            Bin_dir   = self._bin_dir()
            Path_line = f'if ($env:PATH -notlike "*{Bin_dir}*") {{ $env:PATH = "{Bin_dir};$env:PATH" }}'

        else:

            Shell = os.environ.get("SHELL", "")
            Rc    = os.path.join(os.path.expanduser("~"), ".zshrc" if "zsh" in Shell else ".bashrc")

            q_term      = shlex.quote(terminal_path)
            q_act       = shlex.quote(activators_path)
            Source_line = (f"[ -f {q_term} ] && source {q_term}\n"
                           f"[ -f {q_act} ] && source {q_act}")

            Bin_dir   = shlex.quote(self._bin_dir())
            Path_line = f'case ":$PATH:" in *:{Bin_dir}:*) ;; *) export PATH={Bin_dir}:"$PATH" ;; esac'

        Existing = ""

        if os.path.isfile(Rc):

            with open(Rc, "r", encoding = "utf-8") as handle:

                Existing = handle.read()

        Block = f"{Begin}\n{Path_line}\n{Source_line}\n{End}\n"

        if Begin in Existing and End in Existing:

            Head    = Existing.split(Begin)[0]
            Tail    = Existing.split(End, 1)[1]
            Updated = Head + Block + Tail.lstrip("\n")

            with open(Rc, "w", encoding = "utf-8") as handle:

                handle.write(Updated)

            print(f"♻️  Auto-load atualizado em {Rc}")

            return

        Prefix = "" if (not Existing or Existing.endswith("\n")) else "\n"

        os.makedirs(os.path.dirname(Rc) or ".", exist_ok = True)

        with open(Rc, "a", encoding = "utf-8") as handle:

            handle.write(Prefix + Block)

        print(f"✅ Auto-load adicionado em {Rc} — abra um novo terminal ou rode: source {Rc}")



class Trigger(Pull):

    Trigger_class = ProjectBoxInstaller



entrypoint = run_trigger(Trigger)
