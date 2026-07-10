from Project_box.Tools.Build_box.Build_box import BuildBox
from Project_box.Terminal.Caller import Pull
from Project_box.Terminal.Entrypoint import run_trigger
from Project_box.Cli.Project_box_install import ProjectBoxInstaller
from Project_box.Cli.Project_box_remove import ProjectBoxRemover
from Project_box.Cli.Project_box_add_help import ProjectBoxAddHelp
from Project_box.Cli.Project_box_config import ProjectBoxConfig
from Project_box.Cli.Project_box_init import ProjectBoxInit
import os
import sys
import json
import tomllib
import argparse



class ProjectBoxCLI:

    def __init__(self):

        self.Subcommand = None
        self.Config = None
        self.Project_name = None
        self.Root = None
        self.Mode = "up"
        self.Run_env = None
        self.Confirm = False
        self.Train_mode = None
        self.Re_load = False
        self.Stage = None
        self.Concurrency = 30
        self.Specs = None

        self.Tool_call = None
        _cfg = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))
        self.Registry_file = os.path.join(_cfg, "Project_box_cli", "Resources", "User_config", "project_lookup.json")
        self.Help_json_file         = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "Resources", "Install", "Configs", "Build_help.json"))
        self.Projects_resume_file    = os.path.join(_cfg, "Project_box_cli", "Resources", "User_config", "Projects_resume.json")


    def run(self):

        self._entry_point()
        self._resolve_project()
        if self.Mode != "docker" and self.Subcommand != "Python":
            print(f"🖥️ 📌  Projeto: {self.Project_name}")
        self._make_call()

        BuildBox(**self.Tool_call).launch()


    def _make_call(self):

        self.Tool_call  =  {"Subcommand":  self.Subcommand,
                            "Config":      self.Config,
                            "Root":        self.Root,
                            "Project":     self.Project_name,
                            "Mode":        self.Mode,
                            "Run_env":     self.Run_env,
                            "Confirm":     self.Confirm,
                            "Train_mode":  self.Train_mode,
                            "Re_load":     self.Re_load,
                            "Stage":       self.Stage,
                            "Concurrency": self.Concurrency,
                            "Specs":       self.Specs,
                                }


    def _entry_point(self):

        if not sys.argv[1:2] or sys.argv[1:2] == ["Status"]:

            self._show_status()

            exit(0)

        if sys.argv[1:2] in [["Help"], ["--help"], ["-h"]]:

            self._show_help()

            exit(0)

        if sys.argv[1:2] == ["List"]:

            self._list_projects()

            exit(0)

        if sys.argv[1:2] == ["Add"]:

            if "--help" in sys.argv[2:] or "-h" in sys.argv[2:]:
                self._show_command_help("Add")
                exit(0)

            ProjectBoxInstaller().run(sys.argv[2:])

            exit(0)

        if sys.argv[1:2] == ["Remove"]:

            if "--help" in sys.argv[2:] or "-h" in sys.argv[2:]:
                self._show_command_help("Remove")
                exit(0)

            ProjectBoxRemover().run(sys.argv[2:])

            exit(0)

        if sys.argv[1:2] == ["Init"]:

            if sys.argv[2:3] == ["Repo"]:

                if "--help" in sys.argv[3:] or "-h" in sys.argv[3:]:
                    self._show_command_help("Init Repo")
                    exit(0)

                ProjectBoxInit().run(sys.argv[3:], require_repo = True)

                exit(0)

            if "--help" in sys.argv[2:] or "-h" in sys.argv[2:]:
                self._show_command_help("Init")
                exit(0)

            ProjectBoxInit().run(sys.argv[2:])

            exit(0)

        if len(sys.argv) >= 3 and sys.argv[2] == "Python":

            self.Project_name = sys.argv[1]
            self.Subcommand   = "Python"
            sub = sys.argv[3] if len(sys.argv) > 3 else ""

            if   sub == "List":              self.Mode = "list"
            elif sub == "--docker":          self.Mode = "docker"
            elif sub == "App":               self.Mode = "app"
            elif sub == "Snap":              self.Mode = "snap"
            elif sub in ("--down", "down"):  self.Mode = "down"
            elif sub == "--help":            self._show_command_help("Python"); exit(0)
            else:                            self.Mode = "none"

            return

        if len(sys.argv) >= 3 and sys.argv[2] == "Add_help":

            if "--help" in sys.argv[3:] or "-h" in sys.argv[3:]:
                self._show_command_help("Add_help")
                exit(0)

            ProjectBoxAddHelp().run(sys.argv[1], sys.argv[3:])

            exit(0)

        if len(sys.argv) >= 3 and sys.argv[2] == "Config":

            if "--help" in sys.argv[3:] or "-h" in sys.argv[3:]:
                self._show_command_help("Config")
                exit(0)

            ProjectBoxConfig().run(sys.argv[1], sys.argv[3:])

            exit(0)

        Cli_call = argparse.ArgumentParser(description = "Project_box_cli — build system multi-projeto (substitui o make)", add_help = False)

        Cli_call.add_argument("Project",
                              help = "Nome do projeto registrado (rode 'Project_box_cli Help' para listar)."
                                  )

        Cli_call.add_argument("Subcommand",
                              choices = ["Build_python_local",
                                         "Build_python_robot",
                                         "Build_docker",
                                         "Launch_docker",
                                         "Clean_experiments",
                                         "Server_local",
                                         "Server_robot",
                                         "Build_data",
                                         "Engage_hyperdrive",
                                         "Help",
                                            ],
                              help = "Comando a executar."
                                  )

        Cli_call.add_argument("--Config", default = "Environment/Config.json", help = "Arquivo de config (passthrough).")

        Cli_call.add_argument("--up", action = "store_true", help = "Python_env/Snap: ativa a venv na MESMA janela (padrão).")

        Cli_call.add_argument("--down", action = "store_true", help = "Python_env/Snap: desativa a venv ativa na MESMA janela.")

        Cli_call.add_argument("--docker", action = "store_true", help = "Python_env: emite só o path do venv para uso em scripts/Docker (sem ativar shell; capturar via $()).")

        Cli_call.add_argument("--env", choices = ["Dev", "Prod"], default = None, help = "Launch_docker / Server_local: ambiente Dev ou Prod — bypassa o menu interativo.")

        Cli_call.add_argument("--yes", action = "store_true", help = "Clean_experiments: confirma a limpeza sem menu interativo (útil em scripts e CI).")

        Cli_call.add_argument("--mode", choices = ["train", "prod"], default = None, help = "Build_data: modo de fusão (train=inner join / prod=left join com placeholder).")

        Cli_call.add_argument("--reload", action = "store_true", help = "Build_data: ignora cache do stage indicado e reprocessa do zero.")

        Cli_call.add_argument("--stage", type = int, default = None, help = "Build_data: roda só o stage N (0-5); assume stages anteriores em cache. Stage 5 requer --specs.")

        Cli_call.add_argument("--concurrency", type = int, default = 30, help = "Build_data: paralelismo para chamadas LLM async no stage 5 (default: 30).")

        Cli_call.add_argument("--specs", type = str, default = None, help = "Build_data: specs do stage (conteúdo livre: número, coluna, path, instrução...; padrão lista JSON). Obrigatório com --stage 5.")

        Cli_call.add_argument("--help", action = "store_true", dest = "cmd_help", help = "Mostra ajuda detalhada do subcomando.")

        Cli_commands = Cli_call.parse_args()

        self.Project_name = Cli_commands.Project
        self.Subcommand   = Cli_commands.Subcommand
        self.Config       = Cli_commands.Config
        self.Mode         = "docker" if Cli_commands.docker else ("down" if Cli_commands.down else "up")
        self.Run_env      = Cli_commands.env
        self.Confirm      = Cli_commands.yes
        self.Train_mode   = Cli_commands.mode
        self.Re_load      = Cli_commands.reload
        self.Stage        = Cli_commands.stage
        self.Concurrency  = Cli_commands.concurrency
        self.Specs        = Cli_commands.specs

        if Cli_commands.cmd_help:

            self._show_command_help(self.Subcommand)

            exit(0)

        if self.Subcommand == "Help":

            if self.Project_name:
                self._show_project_help(self.Project_name)
            else:
                self._show_help()

            exit(0)


    def _resolve_project(self):

        Projects = self._load_registry().get("Projects", {})

        if self.Project_name not in Projects:

            Available = ", ".join(Projects) if Projects else "(nenhum registrado)"

            print(f"❌ Projeto '{self.Project_name}' não registrado. Disponíveis: {Available}")
            print("   Registre com: Project_box_cli Add --repos <caminho_da_raiz_do_projeto>")

            exit(1)

        Root = Projects[self.Project_name]
        Toml_path = os.path.join(Root, "Project.toml")

        if not os.path.isfile(Toml_path):

            print(f"❌ Project.toml não encontrado em '{Root}' (projeto '{self.Project_name}') — registro inconsistente.")

            exit(1)

        detected = self._read_project_name(Toml_path)

        if detected != self.Project_name:

            print(f"❌ Projeto em '{Root}' é '{detected}', esperado '{self.Project_name}' — registro inconsistente.")

            exit(1)

        self.Root = Root


    def _load_registry(self):

        if not os.path.isfile(self.Registry_file):

            return {"Projects": {}}

        with open(self.Registry_file, "r", encoding = "utf-8") as handle:

            return json.load(handle)


    def _read_project_name(self, toml_path):

        with open(toml_path, "rb") as handle:

            data = tomllib.load(handle)

        return data.get("Project", {}).get("Name")


    def _show_status(self):

        Projects = self._load_registry().get("Projects", {})
        Count    = len(Projects)

        print(f"\n💡 Status geral da CLI")
        print(f"   📚 {Count} Projeto(s) registrado(s)")
        print(f"\n📋 Help da CLI: Project_box_cli Help\n")


    def _show_project_help(self, project_name):

        if os.path.isfile(self.Projects_resume_file):
            with open(self.Projects_resume_file, "r", encoding = "utf-8") as handle:
                data = json.load(handle)
        else:
            data = {}

        text = data.get(project_name, f"💭 Sem resumo cadastrado ainda. Adicione com: Project_box_cli {project_name} Add_help --type")

        print(f"\n📦 {project_name}\n")
        print(f"   {text}")
        print()


    def _show_help(self):

        with open(self.Help_json_file, "r", encoding = "utf-8") as handle:
            data = json.load(handle)

        print(data["header"])

        print("⚙️  Configuração")
        print('   📦 Registrar projeto    -> Project_box_cli Add --repos "pasta/do/projeto" | \'["projeto/1","projeto/2"]\'')
        print('   🌱 Criar novo projeto   -> Project_box_cli Init [--path <dir>]  |  Init Repo --repo <url> [--setup]')
        print('   🗑️  Remover projeto      -> Project_box_cli Remove "nome_do_projeto"')
        print("   📋 Help por comando     -> Project_box_cli <Projeto> <Comando> --help")
        print("   📝 Help do projeto      -> Project_box_cli <Projeto> Help | Add_help --type | --file <path>")
        print("   📋 List                 -> Lista projetos ativos nesta CLI")
        print("   💡 Status               -> Contagem de projetos registrados (ou: Project_box_cli sem argumentos)")
        print("")

        print(data["commands"])


    def _list_projects(self):

        Projects = self._load_registry().get("Projects", {})

        if not Projects:
            print("💭 Nenhum projeto registrado. Registre com: Project_box_cli Add --repos <raiz>")
            return

        print("📇 Projetos registrados:\n")

        for name, root in Projects.items():

            desc = ""
            Toml_path = os.path.join(root, "Project.toml")

            if os.path.isfile(Toml_path):

                try:
                    with open(Toml_path, "rb") as handle:
                        data = tomllib.load(handle)
                    desc = data.get("Project", {}).get("Description", "")
                except Exception:
                    pass

            print(f"   📦 {name:<25} {desc}")

        print()


    def _show_command_help(self, cmd):

        with open(self.Help_json_file, "r", encoding = "utf-8") as handle:
            data = json.load(handle)

        entry = data.get(cmd)

        if not entry:
            print(f"❌ Sem ajuda disponível para '{cmd}'.")
            return

        print(f"\n📋 {cmd}")
        print(f"   {entry['desc']}")
        print(f"\n   Uso: {entry['usage']}")

        if entry.get("options"):

            print("\n   Opções:")

            for opt, desc in entry["options"].items():
                print(f"      {opt:<30} {desc}")

        print()



class Trigger(Pull):

    Trigger_class = ProjectBoxCLI



entrypoint = run_trigger(Trigger)
