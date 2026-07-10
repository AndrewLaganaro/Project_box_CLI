from Project_box.Cli.Project_box_install import ProjectBoxInstaller
import argparse
import os
import shutil
import subprocess


class ProjectBoxInit:
    """'Init' e 'Init Repo' têm responsabilidades separadas — um cuida da casca externa
    (sibling de Code/), o outro do projeto dentro de Code/<nome>.

    'Init' (sozinho, sem --repo): SÓ cria a estrutura externa — hoje, Logs/ (sibling de
    Code/, 2 níveis acima de --path). Não cria Project.toml, não copia scaffold, não
    registra nada na CLI — só prepara a casca antes de existir um projeto em Code/.
    --path aqui aponta pra onde o projeto vai morar dentro de Code/ (ex.: Code/<nome>),
    mesma convenção usada por 'Init Repo' — Logs/ é calculado a partir daí.

    'Init Repo' (--repo <url> obrigatório): clona o repositório pra dentro de Code/<nome>
    e cria o Project.toml — e só isso, por padrão. Com --setup, além do .toml também copia
    o scaffold Build/Containers,Languages,Workspace,Server/Startup.sh + os arquivos de
    exemplo (Server.py/Environment/Config_docker.json+Config.json/Services,Routines,Modules
    — round-trip completo via Build_docker/Launch_docker/Server_local/Build_data) e registra
    na CLI (reaproveita ProjectBoxInstaller — mesma fonte única de registro do 'Add').

    Fonte dos templates: Resources/Repo/ (scaffold Repo-wise) — Build/Server/{Docker_Server.py,
    Local_Server.py} e Build/Terminal/* são CLI-only e nunca saem do pacote instalado.

    Se Project.toml já existir na pasta destino (ex.: repo clonado que já é Project_box-managed),
    a geração é pulada — com --setup ainda completa o scaffold Build/ ausente e registra.
    """

    def run(self, args=None, require_repo=False):

        if not require_repo:

            Parsed   = self._parse_args(args, require_repo = False)
            Path     = self._resolve_path(Parsed)
            Logs_dir = self._ensure_logs_dir(Path)

            print(f"📁 Logs/ criado em {Logs_dir}")

            return

        Parsed = self._parse_args(args, require_repo = True)

        if not Parsed.repo:

            print("❌ 'Init Repo' exige --repo <url>.")
            exit(1)

        Path = self._resolve_path(Parsed)

        self._clone(Parsed.repo, Path)

        os.makedirs(Path, exist_ok = True)

        Toml_path = os.path.join(Path, "Project.toml")

        if os.path.isfile(Toml_path):

            print(f"ℹ️  Project.toml já existe em '{Path}' — pulando geração, só completando scaffold/registro.")

        else:

            Name = Parsed.name or os.path.basename(os.path.normpath(Path))

            self._write_project_toml(Toml_path, Name)

            print(f"📝 Project.toml criado em {Toml_path} ([Project].Name = '{Name}')")

        if Parsed.setup:

            Copied = self._copy_scaffold(Path)

            if Copied:

                print(f"🧱 Scaffold Build/ copiado: {', '.join(Copied)}")

            self._write_example_files(Path)

        ProjectBoxInstaller().run(["--repos", Path])


    def _parse_args(self, args, require_repo):

        Cli_call = argparse.ArgumentParser(description = "Cria a estrutura externa (Init) ou clona+escaffolda um projeto em Code/ (Init Repo).")

        Cli_call.add_argument("--path", default = None, help = "Pasta destino (default: nome do repo clonado, ou cwd sem --repo).")

        if require_repo:

            Cli_call.add_argument("--repo",  default = None, help = "URL git a clonar (obrigatório).")
            Cli_call.add_argument("--name",  default = None, help = "[Project].Name (default: nome da pasta).")
            Cli_call.add_argument("--setup", action = "store_true", help = "Além do clone + .toml, copia o scaffold Build/Languages,Server,Terminal e os exemplos.")

        return Cli_call.parse_args(args)


    def _resolve_path(self, parsed):

        if parsed.path:

            return os.path.abspath(parsed.path)

        Repo = getattr(parsed, "repo", None)

        if Repo:

            Base = os.path.basename(Repo.rstrip("/"))

            if Base.endswith(".git"):

                Base = Base[:-4]

            return os.path.abspath(Base)

        return os.getcwd()


    def _clone(self, url, path):

        if os.path.isdir(path) and os.listdir(path):

            print(f"❌ Pasta destino '{path}' já existe e não está vazia — recusando clone.")
            exit(1)

        print(f"📥 Clonando {url} -> {path} ...")

        try:

            subprocess.run(["git", "clone", url, path], check = True)

        except FileNotFoundError:

            print("❌ git não encontrado no PATH.")
            exit(1)

        except subprocess.CalledProcessError as e:

            print(f"❌ git clone falhou (exit {e.returncode}).")
            exit(1)


    def _write_project_toml(self, toml_path, name):

        Template_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Resources", "Repo", "Project_toml_example.toml"))

        with open(Template_path, "r", encoding = "utf-8") as handle:

            Content = handle.read()

        Content = Content.replace('Name = "project"', f'Name = "{name}"', 1)

        with open(toml_path, "w", encoding = "utf-8") as handle:

            handle.write(Content)


    def _copy_scaffold(self, path):
        """Copia só o scaffold Repo-wise (Resources/Repo/Build/) — Build/Server/Docker_Server.py,
        Build/Server/Local_Server.py e Build/Terminal/* são CLI-only e NUNCA saem do pacote
        instalado (ver Resources/Repo vs. Build/ na raiz do pacote).

        Build/Server/Startup.sh é copiado à parte (arquivo único, não a pasta Server/ inteira,
        já que os outros 2 scripts de Server/ ficam de fora).
        """

        Src_repo  = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Resources", "Repo", "Build"))
        Dst_build = os.path.join(path, "Build")

        Copied = []

        for Sub in ("Containers", "Languages", "Workspace"):

            Src = os.path.join(Src_repo, Sub)
            Dst = os.path.join(Dst_build, Sub)

            if not os.path.isdir(Src) or os.path.isdir(Dst):

                continue

            shutil.copytree(Src, Dst, ignore = shutil.ignore_patterns("__pycache__", "*.pyc"))

            Copied.append(Sub)

        Startup_src = os.path.join(Src_repo, "Server", "Startup.sh")
        Startup_dst = os.path.join(Dst_build, "Server", "Startup.sh")

        if os.path.isfile(Startup_src) and not os.path.isfile(Startup_dst):

            os.makedirs(os.path.dirname(Startup_dst), exist_ok = True)

            shutil.copyfile(Startup_src, Startup_dst)

            Copied.append("Server/Startup.sh")

        return Copied


    def _ensure_logs_dir(self, path):
        """Cria Logs/ sibling de Code/ (2 níveis acima da raiz do projeto).

        Convenção fixa (não busca em 1 ou 2 níveis como o Build_box faz p/ Languages/)
        porque o fallback do compose (${LOGS_DEV:-../../../../Logs}, em Build/Containers/)
        é um path relativo fixo de 4 níveis == 2 níveis acima de `path` — pra bater com
        esse default sem precisar de --set logs_dev, a pasta tem que nascer exatamente aí.
        """

        Logs_dir = os.path.normpath(os.path.join(path, "..", "..", "Logs"))

        os.makedirs(Logs_dir, exist_ok = True)

        return Logs_dir


    def _write_example_files(self, path):
        """Server.py + Environment/{Config_docker.json,Config.json} + Services/Pipeline_service.py +
        Routines/*.py + Modules/*.py de exemplo — completam o round-trip
        Build_docker/Launch_docker/Server_local/Build_data de ponta a ponta num projeto
        novo. Idempotente: só cria
        o que ainda não existir (nunca sobrescreve um Server.py/config real do projeto)."""

        Resources = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Resources", "Repo"))

        Server_dst = os.path.join(path, "Server.py")

        if not os.path.isfile(Server_dst):

            shutil.copyfile(os.path.join(Resources, "Server_example.py"), Server_dst)

            print(f"🐍 Server.py de exemplo criado em {Server_dst}")

        Env_dir = os.path.join(path, "Environment")
        Config_docker_dst = os.path.join(Env_dir, "Config_docker.json")

        if not os.path.isfile(Config_docker_dst):

            os.makedirs(Env_dir, exist_ok = True)

            shutil.copyfile(os.path.join(Resources, "Environment", "Config_docker_example.json"), Config_docker_dst)

            print(f"⚙️  Environment/Config_docker.json de exemplo criado em {Config_docker_dst}")

        Config_local_dst = os.path.join(Env_dir, "Config.json")

        if not os.path.isfile(Config_local_dst):

            os.makedirs(Env_dir, exist_ok = True)

            shutil.copyfile(os.path.join(Resources, "Environment", "Config_example.json"), Config_local_dst)

            print(f"⚙️  Environment/Config.json de exemplo criado em {Config_local_dst}")

        Services_dir = os.path.join(path, "Services")
        Pipeline_service_dst = os.path.join(Services_dir, "Pipeline_service.py")

        if not os.path.isfile(Pipeline_service_dst):

            os.makedirs(Services_dir, exist_ok = True)

            shutil.copyfile(os.path.join(Resources, "Services", "Pipeline_service_example.py"), Pipeline_service_dst)

            print(f"🐍 Services/Pipeline_service.py de exemplo criado em {Pipeline_service_dst}")

        Routines_dir = os.path.join(path, "Routines")

        for Name in ("Sample_data_Routine", "Sample_report_Routine"):

            Dst = os.path.join(Routines_dir, f"{Name}.py")

            if not os.path.isfile(Dst):

                os.makedirs(Routines_dir, exist_ok = True)

                shutil.copyfile(os.path.join(Resources, "Routines", f"{Name}_example.py"), Dst)

                print(f"🐍 Routines/{Name}.py de exemplo criado em {Dst}")

        Modules_dir = os.path.join(path, "Modules")

        for Name in ("Sample_reader_Module", "Sample_writer_Module", "Sample_formatter_Module", "Sample_notifier_Module"):

            Dst = os.path.join(Modules_dir, f"{Name}.py")

            if not os.path.isfile(Dst):

                os.makedirs(Modules_dir, exist_ok = True)

                shutil.copyfile(os.path.join(Resources, "Modules", f"{Name}_example.py"), Dst)

                print(f"🐍 Modules/{Name}.py de exemplo criado em {Dst}")
