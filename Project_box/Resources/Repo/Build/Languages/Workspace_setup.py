from pathlib import Path
from dataclasses import dataclass, field
import os
import json
import shutil
import platform
import subprocess
import re
import tomllib
import argparse as Terminal


@dataclass
class WorkspaceSpecs:

    Terminal: bool = field(default_factory = bool)
    Runner: str = field(default_factory = str)


class ExecutionEnvironment:

    def __init__(self):

        # CWD quando o build roda = raiz do repo.
        # Layout: Code/<repo>/ e Languages/ são sempre irmãos dentro de Project/
        #   Docker : /Project/Code/<repo> → Languages 2 níveis acima (/Project/Languages)
        #   Local  : .../Project/Code/<repo> → Languages 2 níveis acima (.../Project/Languages)
        self.Application_dir = Path.cwd()

        self.Project_dir = self.Application_dir.parent.parent / "Languages"

        self.System = platform.system()

        self.Project_toml = self.Application_dir / "Project.toml"

        self.Env_name   = f"{self._project_name()}_env"
        self.Os_subdir  = "Windows" if self.System == "Windows" else "Linux"
        self.Python_dir = self.Project_dir / self.Os_subdir / "Python" / self.Env_name

        # requirements baseline em Build/Workspace/; requirements_full.txt (freeze) fica na root (gerado pelo _save_specs)
        # Override via 'Project_box_cli <projeto> Config --set Requirements_path=...'
        self.Req_file    = self.Application_dir / self._config_override("Requirements_path", os.path.join("Build", "Workspace", "Requirements.txt"))
        self.Req_full    = self.Application_dir / "requirements_full.txt"

        self.Reqs = self.Req_full if self.Req_full.exists() else self.Req_file

        self.Runner = "Human"
        self.Uninstall_flag = False
        self.Snap_flag = False
        self.Terminal_args = None

        # --- Snap: ambiente mínimo para a fase Cloud (pré-build) ---
        # Path: Languages/{OS}/Python/Snap/
        self.Snap_dir = self.Project_dir / self.Os_subdir / "Python" / "Snap"
        # Override via 'Project_box_cli <projeto> Config --set Requirements_snap=...'
        self.Snap_req_file = self.Application_dir / self._config_override("Requirements_snap", os.path.join("Build", "Workspace", "Requirements_Snap.txt"))

        self.Snap_installer_pip = (self.Snap_dir / "Scripts" / "pip.exe" if self.System == "Windows"
                                   else self.Snap_dir / "bin" / "pip")

        self.Snap_installer_uv  = (self.Snap_dir / "Scripts" / "uv.exe" if self.System == "Windows"
                                   else self.Snap_dir / "bin" / "uv")

        self.Snap_python        = (self.Snap_dir / "Scripts" / "python.exe" if self.System == "Windows"
                                   else self.Snap_dir / "bin" / "python")

        self.Installer_uv  =   (self.Python_dir / "Scripts" / "uv.exe" if self.System == "Windows"
                                else self.Python_dir / "bin" / "uv")

        self.Installer_pip  =  (self.Python_dir / "Scripts" / "pip.exe" if self.System == "Windows"
                                else self.Python_dir / "bin" / "pip")

        self.Venv_python = (self.Python_dir / "Scripts" / "python.exe" if self.System == "Windows"
                            else self.Python_dir / "bin" / "python")

        self.Python_command = ("python" if self.System == "Windows" else "python3")


    def _project_name(self) -> str:
        """Lê [Project].Name do Project.toml — usado no nome do venv (<Nome>_env).

        Fallback: nome da pasta do repo, se o Project.toml ainda não existir ou
        o campo estiver ausente.
        """

        if self.Project_toml.exists():

            try:

                data = tomllib.loads(self.Project_toml.read_text(encoding = "utf-8"))
                name = data.get("Project", {}).get("Name")

                if name:

                    return name

            except Exception:

                pass

        return self.Application_dir.name


    def _config_override(self, key: str, default: str) -> str:
        """Lê override de `key` em project_config.json (Project_box_cli) pro projeto atual.

        Fallback silencioso pro default se: arquivo ausente, projeto nunca rodou
        'Project_box Config' pra essa chave, ou qualquer erro de leitura/parse —
        script continua funcionando igual hoje pra quem nunca configurou nada."""

        try:

            cfg_dir  = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))
            cfg_file = os.path.join(cfg_dir, "Project_box_cli", "Resources", "User_config", "project_config.json")

            with open(cfg_file, "r", encoding = "utf-8") as handle:

                data = json.load(handle)

            return data.get("Projects", {}).get(self._project_name(), {}).get(key, default)

        except Exception:

            return default


    def build_code_environment(self):

        print("\n🚀 Iniciando setup do ambiente Python...")

        if self.Project_toml.exists():

            data          = tomllib.loads(self.Project_toml.read_text(encoding = "utf-8"))
            fixed_version = data.get("Project", {}).get("Python_version")
            status        = data.get("Application_env", {}).get("Status", "Empty")

            print(f"📦📝 Projeto pré-configurado: {self.Application_dir.name}")
            print(f"📌🐍 Versão Python: {fixed_version} | Status={status}")

            if status == "done":

                print("✅   Ambiente já instalado — sincronizando pacotes...")

                if not self.Installer_uv.exists():

                    print("⚠️   uv não encontrado no ambiente — reinstalando instaladores...")

                    self._setup_installers()

                self._install_requirements()

            else:

                self._create_python_env('configured', fixed_version = fixed_version)

                self._setup_installers()

                self._install_requirements()

                self._save_specs(fixed_version = fixed_version)

            print(f"✅   Ambiente de Aplicação configurado [{self.Env_name}]")

        else:

            print(f"📦📝 Projeto em Setup...")

            self._create_python_env('new')

            self._setup_installers()

            self._install_requirements()

            self._save_specs()

            print(f"✅   Ambiente de Aplicação configurado [{self.Env_name}]")


    def _setup_installers(self):

        print("🔄   Atualizando pip...")

        subprocess.check_call([str(self.Venv_python), "-m", "pip", "install", "--upgrade", "pip"])

        print("🔧   Instalando uv...")

        subprocess.check_call([str(self.Installer_pip), "install", "uv", "--break-system-packages"])


    def _install_requirements(self):

        print(f"📦🔄 Instalando dependências de {self.Reqs}...")

        subprocess.check_call([str(self.Installer_uv), "pip", "install", "-r", str(self.Reqs), "--python", str(self.Venv_python)])


    def _create_python_env(self, state = 'new', fixed_version = None):

        print(f"🐍   Criando ambiente virtual Python {fixed_version if fixed_version else ''}...")

        # uv ainda não está instalado neste ponto — sempre python -m venv
        subprocess.check_call([self.Python_command, "-m", "venv", str(self.Python_dir)])


    def _save_specs(self, fixed_version = None):

        python_version = fixed_version

        if fixed_version is None:

            print("📝   Salvando lista completa de pacotes instalados em requirements_full.txt...")

            with open(self.Req_full, "w", encoding = "utf-8") as requirements_file:

                subprocess.check_call([str(self.Installer_uv), "pip", "freeze", "--python", str(self.Venv_python)], stdout = requirements_file)

            result     = subprocess.run([str(self.Installer_uv), "pip", "list"], stdout = subprocess.PIPE, stderr = subprocess.PIPE, text = True)
            info_output = result.stderr
            ansi_escape = re.compile(r'\x1B\[[0-?]*[ -/]*[@-~]')

            for raw_line in info_output.splitlines():

                line = ansi_escape.sub('', raw_line)

                if line.startswith("Using Python"):

                    parts = line.split()

                    if len(parts) >= 3:

                        python_version = parts[2]

                        break

        if python_version:

            self._write_project_toml({"Project":         {"Python_version": python_version},
                                      "Application_env": {"Status": "done"}})

        print(f"📌   Versão Python: {python_version} | Status=done gravado em {self.Project_toml}")


    def _write_project_toml(self, updates: dict) -> None:
        """Atualiza valores pontuais em Project.toml preservando o restante intacto.

        Substituição cirúrgica por linha — só toca as chaves presentes em `updates`.
        Seções manuais (Starter, Options, Project.Urls, etc.) ficam byte a byte iguais.
        Se uma chave não existir na seção, é inserida logo após o cabeçalho dela.
        """

        if not self.Project_toml.exists():
            return

        def _fmt(v):
            if isinstance(v, bool): return "true" if v else "false"
            if isinstance(v, str):  return f'"{v}"'
            return str(v)

        lines = self.Project_toml.read_text(encoding = "utf-8").splitlines()

        for section, kv in updates.items():

            current_section = None
            key_lines       = {}   # key -> índice da linha
            section_header  = None

            for i, line in enumerate(lines):

                stripped = line.strip()

                if stripped.startswith("[") and stripped.endswith("]"):
                    current_section = stripped[1:-1]
                    if current_section == section:
                        section_header = i
                    continue

                if current_section == section and "=" in stripped and not stripped.startswith("#"):
                    key = stripped.split("=")[0].strip()
                    if key in kv:
                        key_lines[key] = i

            for key, value in kv.items():

                new_line = f"{key} = {_fmt(value)}"

                if key in key_lines:
                    lines[key_lines[key]] = new_line

                elif section_header is not None:
                    lines.insert(section_header + 1, new_line)

        self.Project_toml.write_text("\n".join(lines) + "\n", encoding = "utf-8")


    # ─── Snap ─────────────────────────────────────────────────────────────────

    def build_snap_environment(self):
        """Cria/atualiza o ambiente Snap: venv mínima + uv + Requirements-Snap.txt.

        Snap é o env da fase Cloud (pré-build): Docker_Server.py, Local_Server.py
        e demais scripts que rodam antes/fora do container. Fica em:
            Languages/{OS}/Python/Snap/
        Se o venv já existir, pula criação e instaladores — só sincroniza pacotes.
        """

        print("\n⚡ Iniciando setup do ambiente Snap...")
        print(f"📁   Destino: {self.Snap_dir}")

        status = "Empty"
        if self.Project_toml.exists():
            data   = tomllib.loads(self.Project_toml.read_text(encoding="utf-8"))
            status = data.get("Pre_build_env", {}).get("Status", "Empty")

        snap_exists = self.Snap_python.exists()

        if status == "done" and snap_exists:
            print("✅   Snap já existe — sincronizando dependências...")
            self._install_snap_requirements()

        else:
            if not snap_exists:
                if status == "done":
                    print("⚠️   Snap marcado como done mas não encontrado — reinstalando...")
                self._create_snap_env()
                self._setup_snap_installers()
            self._install_snap_requirements()
            if status != "done":
                self._write_project_toml({"Pre_build_env": {"Status": "done"}})

        print(f"✅   Ambiente de Pré-build configurado [Snap]")


    def _create_snap_env(self):

        print(f"🐍   Criando ambiente virtual Snap...")

        subprocess.check_call([self.Python_command, "-m", "venv", str(self.Snap_dir)])


    def _setup_snap_installers(self):

        print("🔄   Atualizando pip (Snap)...")

        subprocess.check_call([str(self.Snap_python), "-m", "pip", "install", "--upgrade", "pip"])

        print("🔧   Instalando uv (Snap)...")

        subprocess.check_call([str(self.Snap_installer_pip), "install", "uv", "--break-system-packages"])


    def _install_snap_requirements(self):

        if not self.Snap_req_file.exists():

            print(f"⚠️   {self.Snap_req_file} não encontrado — nenhuma dependência instalada no Snap.")
            return

        print(f"📦🔄 Instalando dependências Snap de {self.Snap_req_file}...")

        subprocess.check_call([str(self.Snap_installer_uv), "pip", "install", "-r",
                                str(self.Snap_req_file), "--python", str(self.Snap_python)])


    # ─── Setup principal ──────────────────────────────────────────────────────

    def set_specs(self):

        current_runner = self.Runner

        if self.Terminal_args:

            current_runner = self.Terminal_args.runner

            if self.Terminal_args.uninstall:

                self.Uninstall_flag = True

            if self.Terminal_args.snap:

                self.Snap_flag = True

        return WorkspaceSpecs(Terminal = True, Runner = current_runner)


    def entry_point(self):

        CliCall = Terminal.ArgumentParser(description = "Setup ou remoção do ambiente Python.")

        CliCall.add_argument("-r", "--runner", type = str, default = "Human", help = "Runner: Human ou Docker")

        CliCall.add_argument("--uninstall", action = "store_true", help = "Remove a venv da aplicação em vez de instalar.")

        CliCall.add_argument("--snap", action = "store_true", help = "Cria/atualiza o ambiente Snap (pré-build / fase Cloud).")

        self.Terminal_args = CliCall.parse_args()


    def menu(self):

        # set_specs aplica Runner, Uninstall_flag e Snap_flag a partir dos args CLI
        if (New := self.set_specs()).Terminal:

            self.Runner = New.Runner

        # --snap: constrói só o ambiente Snap (pré-build / fase Cloud) e sai
        if self.Snap_flag:

            self.build_snap_environment()
            return

        # --uninstall: remove a venv da aplicação e sai
        if self.Uninstall_flag:

            if self.Python_dir.exists():

                shutil.rmtree(self.Python_dir)
                print("🗑️ Ambiente Python removido com sucesso!")

            else:

                print("ℹ️  Nenhum ambiente Python encontrado para remover.")

            return

        # Caminho único — Human e Docker convergem aqui (Runner é só rótulo cosmético agora)
        if self.Runner == "Docker":

            print("🐳 Runner Docker — instalando ambiente da aplicação...")

        self.build_code_environment()



if __name__ == "__main__":

    env = ExecutionEnvironment()

    env.entry_point()

    env.menu()
