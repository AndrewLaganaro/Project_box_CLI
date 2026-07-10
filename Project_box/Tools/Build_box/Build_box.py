import importlib.resources
import os
import platform
import subprocess
import sys

from Project_box.Cli.Project_box_config import ProjectBoxConfig



class BuildBox:

    def __init__(self, Subcommand: str, Config: str = None, Root: str = None, Project: str = None, Mode: str = "up", Run_env: str = None, Confirm: bool = False, Train_mode: str = None, Re_load: bool = False, Stage: int = None, Concurrency: int = 30, Specs: str = None):

        self.Subcommand  = Subcommand
        self.Config      = Config
        self.Project     = Project
        self.Mode        = Mode
        self.Run_env     = Run_env
        self.Confirm     = Confirm
        self.Train_mode  = Train_mode
        self.Re_load     = Re_load
        self.Stage       = Stage
        self.Concurrency = Concurrency
        self.Specs       = Specs

        self.Root = Root if Root else os.getcwd()

        self.Dispatch  =  {"Build_python_local": self._build_python_local,
                           "Build_python_robot": self._build_python_robot,
                           "Build_docker":       self._build_docker,
                           "Launch_docker":      self._launch_docker,
                           "Clean_experiments":  self._clean_experiments,
                           "Server_local":       self._server_local,
                           "Server_robot":       self._server_robot,
                           "Build_data":         self._build_data,
                           "Engage_hyperdrive":  self._engage_hyperdrive,
                           "Python":             self._python,
                           "Python_env":         self._python_env,
                           "Snap":               self._snap_shell
                                }


    def launch(self):

        Action = self.Dispatch.get(self.Subcommand)

        if Action is None:

            print(f"❌ Comando desconhecido: {self.Subcommand}")

            return False

        return Action()


    @staticmethod
    def detect_os():

        return "Windows" if platform.system() == "Windows" else "Linux"


    @staticmethod
    def python_cmd():

        return "python" if platform.system() == "Windows" else "python3"


    @staticmethod
    def server_target():

        return "Server_linux"


    def _app_python(self):

        Os_subdir = "Windows" if platform.system() == "Windows" else "Linux"
        Suffix    = os.path.join("Scripts", "python.exe") if platform.system() == "Windows" else os.path.join("bin", "python")

        for levels in [1, 2]:
            Languages = os.path.normpath(os.path.join(self.Root, *[".."] * levels, "Languages"))
            if os.path.isdir(Languages):
                App = os.path.join(Languages, Os_subdir, "Python", f"{self.Project}_env", Suffix)
                if os.path.isfile(App):
                    return App

        print(f"❌ Python do App venv não encontrado — rode antes: Project_box_cli {self.Project} Build_python_local")
        return None


    def _python(self):

        if self.Mode == "docker":
            return self._venv_path_emit()

        if self.Mode == "list":
            return self._list_python_envs()

        if self.Mode == "app":
            return self._activation_fallback("Python App")

        if self.Mode == "snap":
            return self._activation_fallback("Python Snap")

        if self.Mode == "down":
            return self._activation_fallback("Python --down")

        return True


    def _list_python_envs(self):

        Os_subdir = "Windows" if platform.system() == "Windows" else "Linux"

        base = None
        for levels in [1, 2]:
            languages = os.path.normpath(os.path.join(self.Root, *[".."] * levels, "Languages"))
            if os.path.isdir(languages):
                base = os.path.join(languages, Os_subdir, "Python")
                break

        def env_path(name):
            return os.path.normpath(os.path.join(base, name)) if base else "❌ Languages/ não encontrado"

        envs = [
            ("1️⃣", "🐍", "App",  env_path(f"{self.Project}_env")),
            ("2️⃣", "⚡", "Snap", env_path("Snap")),
        ]

        print(f"\n📇 Ambientes Python — {self.Project}:\n")
        for num, emoji, name, path in envs:
            print(f"  {num}  {emoji}  {name:<4}  {path}")
        print()
        return True


    def _python_env(self):

        if self.Mode == "docker":
            return self._venv_path_emit()

        return self._activation_fallback("Python App")


    def _venv_path_emit(self):
        """Emite o path absoluto do venv do projeto — capturável via $() em scripts/Startup.sh.
        Tenta 1 nível acima (Docker: Root=/Project/Code) e depois 2 (WSL: Root=.../Code/<repo>)."""

        Os_subdir = "Windows" if platform.system() == "Windows" else "Linux"

        for levels in [1, 2]:
            Languages = os.path.normpath(os.path.join(self.Root, *[".."] * levels, "Languages"))
            if os.path.isdir(Languages):
                Venv = os.path.join(Languages, Os_subdir, "Python", f"{self.Project}_env")
                print(os.path.normpath(Venv))
                return True

        print(f"❌ Languages/ não encontrado a partir de {self.Root}")
        return False


    def _snap_shell(self):

        return self._activation_fallback("Snap")


    def _activation_fallback(self, Sub):

        Rc = "~/.zshrc" if "zsh" in os.environ.get("SHELL", "") else "~/.bashrc"

        print("⚠️  A ativação de ambiente é feita pela função de shell do Project_box_cli, ainda não carregada neste terminal.")
        print(f"   Carregue-a com:  source {Rc}   (ou abra um novo terminal)")
        print(f"   Depois rode:     Project_box_cli {self.Project} {Sub}   (use --down para desativar)")

        return True


    def _build_python_local(self):

        print("⚙️  Configurando ambiente Python...")

        Runner       = self.python_cmd()
        Setup_script = self._path_override("Workspace_setup_path", os.path.join("Build", "Languages", "Workspace_setup.py"))

        if not self._run([Runner, Setup_script, "--snap"]):

            return False

        if not self._run([Runner, Setup_script]):

            return False

        self._reload_hint()

        return True


    def _build_python_robot(self):

        print("⚙️  Configurando ambiente Python...")

        Runner       = self.python_cmd()
        Setup_script = self._path_override("Workspace_setup_path", os.path.join("Build", "Languages", "Workspace_setup.py"))

        return self._run([Runner, Setup_script, "--runner", "Docker"])


    def _build_docker(self):

        Docker_server = self._cli_internal_path("Server/Docker_Server.py")

        return self._run([sys.executable, Docker_server, "--action", "build"])


    def _launch_docker(self):

        Docker_server = self._cli_internal_path("Server/Docker_Server.py")

        if self.Run_env:
            return self._run([sys.executable, Docker_server, "--action", "run", "--Env", self.Run_env])

        return self._run([sys.executable, Docker_server, "--action", "run_interactive"])


    def _clean_experiments(self):

        Docker_server = self._cli_internal_path("Server/Docker_Server.py")

        if self.Confirm:
            return self._run([sys.executable, Docker_server, "--action", "clean"])

        return self._run([sys.executable, Docker_server, "--action", "clean_interactive"])


    def _server_local(self):

        Launcher = self._cli_internal_path("Server/Local_Server.py")
        Cmd      = [sys.executable, Launcher]

        if self.Run_env:
            Cmd += ["--env", self.Run_env]

        return self._run(Cmd)


    def _server_robot(self):
        # └── 🐳☁️ Boot dentro de um Linux (container Docker, WSL, ou exec numa instância
        #     rodando em Azure Container Apps) — env vars já injetadas pela plataforma/compose,
        #     não usa Config.json. É o mesmo comando usado no CMD do estágio `published` do
        #     Dockerfile de exemplo (via tini); o estágio `dev-test` chama Startup.sh direto,
        #     sem passar por aqui. Também serve para (re)start manual dentro do ambiente já provisionado.

        return self._boot_server()


    def _boot_server(self):

        Startup = self._path_override("Startup_path", os.path.join("Build", "Server", "Startup.sh"))
        #    └── ⚙️ os.execvp substitui o processo da CLI (sem subprocess) — Startup.sh vira
        #        PID 1 de verdade (ou filho direto do tini), sem camada Python bloqueada no meio
        os.execvp("bash", ["bash", Startup])


    def _build_data(self):

        if not self.Train_mode:
            raise SystemExit(
                "\n❌ Flag --mode obrigatória para Build_data: train ou prod\n"
                "   --mode train → inner join, só linhas rotuladas\n"
                "   --mode prod  → left join, preserva placeholders\n"
                "\n   Uso: Project_box_cli <Projeto> Build_data --mode <train|prod> [--reload]\n"
            )

        App = self._app_python()
        if App is None:
            return False

        Script = self._path_override("Pipeline_service_path", os.path.join("Services", "Pipeline_service.py"))
        Cmd    = [App, Script, "--mode", self.Train_mode]

        if self.Re_load:
            Cmd.append("--reload")

        if self.Stage is not None:
            Cmd += ["--stage", str(self.Stage)]

        if self.Concurrency != 30:
            Cmd += ["--concurrency", str(self.Concurrency)]

        if self.Specs:
            Cmd += ["--specs", self.Specs]

        return self._run(Cmd)


    def _engage_hyperdrive(self):

        print("🚀 [Engage_hyperdrive] Build_python_local → Build_docker → Launch_docker")

        if not self._build_python_local():
            return False

        if not self._build_docker():
            return False

        self.Run_env = self.Run_env or "Prod"
        return self._launch_docker()


    def _path_override(self, key, default):
        """Path do script (relativo a self.Root), com override em project_config.json — mesma
        chave/mecanismo usado pelo comando Config. Se algo falhar na leitura, cai no default."""

        try:

            return ProjectBoxConfig().resolve(self.Project, key) or default

        except Exception:

            return default


    def _cli_internal_path(self, relative):
        """Path absoluto de um script CLI-only (Build/Server/Docker_Server.py, Local_Server.py)
        dentro do próprio pacote Project_box instalado — não é config de projeto (não faz sentido
        um repo sobrescrever onde o script interno da própria CLI mora), por isso resolvido via
        importlib.resources em vez de ProjectBoxConfig/project_config.json."""

        return str(importlib.resources.files("Project_box.Build") / relative)


    def _run(self, args):

        Result = subprocess.run(args, cwd = self.Root, env = self._env())

        if Result.returncode != 0:

            print(f"❌ Comando falhou (exit {Result.returncode}): {' '.join(args)}")

            return False

        return True


    def _env(self):

        Environment = os.environ.copy()

        Environment["PYTHONPATH"]    = self.Root
        Environment["LANG"]          = Environment.get("LANG", "en_US.UTF-8")

        if self.Project:
            Environment["Project_Name"] = self.Project

        return Environment


    def _reload_hint(self):

        Rc = "~/.zshrc" if "zsh" in os.environ.get("SHELL", "") else "~/.bashrc"

        col1 = [
            "🐍 Ambiente de aplicação",
            "⚡ Ambiente de pré-build Docker",
        ]
        col2 = [
            f"Project_box_cli {self.Project} Python App",
            f"Project_box_cli {self.Project} Python Snap",
        ]
        width = max(len(s) for s in col1)

        print("")
        for left, right in zip(col1, col2):
            print(f"{left.ljust(width)}  |  {right}")
        print(f"   (desative com --down; na 1ª vez carregue a função: source {Rc} ou abra novo terminal)")
