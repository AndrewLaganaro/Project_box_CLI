import argparse
import json
import os


class ProjectBoxConfig:
    """Config por projeto: paths que os scripts de Build/ (Workspace_setup.py, Startup.sh) e
    Services/ precisam e que variam de repo pra repo.

    Docker_Server.py e Local_Server.py são CLI-only (não vivem mais dentro do projeto) —
    seus paths são resolvidos direto em Build_box.py via importlib.resources, sem passar
    por aqui: não faz sentido o projeto sobrescrever onde o script interno da própria CLI mora.

    Só grava overrides explícitos em project_config.json — chave ausente = usa o
    default abaixo. Isso garante que um projeto que nunca rodou 'Config' continua
    funcionando com o mesmo comportamento hardcoded de hoje (fallback permanente).
    """

    Defaults = {
        "Compose_path":          "Build/Containers/Docker-compose-application.yaml",
        "Requirements_path":     "Build/Workspace/Requirements.txt",
        "Requirements_snap":     "Build/Workspace/Requirements_Snap.txt",
        "Server_entry":          "Server.py",
        "Workspace_setup_path":  "Build/Languages/Workspace_setup.py",
        "Startup_path":          "Build/Server/Startup.sh",
        "Pipeline_service_path": "Services/Pipeline_service.py",
    }

    def __init__(self):

        _cfg = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))
        self.Config_file   = os.path.join(_cfg, "Project_box_cli", "Resources", "User_config", "project_config.json")
        self.Registry_file = os.path.join(_cfg, "Project_box_cli", "Resources", "User_config", "project_lookup.json")


    def run(self, project_name, args=None):

        self._check_registered(project_name)

        Parsed = self._parse_args(args)

        if not Parsed.set and not Parsed.unset:

            self._show(project_name)

            return

        Config    = self._load_config()
        Projects  = Config.setdefault("Projects", {})
        Overrides = Projects.setdefault(project_name, {})

        for raw in (Parsed.set or []):

            Key, Sep, Value = raw.partition("=")

            if not Sep:

                print(f"❌ Formato inválido em --set '{raw}' — use Chave=Valor.")
                exit(1)

            if Key not in self.Defaults:

                print(f"❌ Chave desconhecida '{Key}'. Válidas: {', '.join(self.Defaults)}")
                exit(1)

            Overrides[Key] = Value

            print(f"🔧 {Key} = {Value}")

        for Key in (Parsed.unset or []):

            if Key not in self.Defaults:

                print(f"❌ Chave desconhecida '{Key}'. Válidas: {', '.join(self.Defaults)}")
                exit(1)

            if Overrides.pop(Key, None) is not None:

                print(f"↩️  {Key} revertido para o padrão ({self.Defaults[Key]})")

            else:

                print(f"ℹ️  {Key} já estava no padrão — nada a reverter.")

        if not Overrides:

            Projects.pop(project_name, None)

        self._save_config(Config)

        self._show(project_name)


    def _parse_args(self, args):

        Cli_call = argparse.ArgumentParser(description = "Configura paths por projeto (Compose_path, Requirements_path, Requirements_snap, Server_entry, Workspace_setup_path, Startup_path, Pipeline_service_path).")

        Cli_call.add_argument("--set",   action = "append", metavar = "Chave=Valor", help = "Define um override (repetível).")
        Cli_call.add_argument("--unset", action = "append", metavar = "Chave",       help = "Remove um override, volta ao padrão (repetível).")

        return Cli_call.parse_args(args)


    def _check_registered(self, project_name):

        Projects = self._load_registry().get("Projects", {})

        if project_name not in Projects:

            Available = ", ".join(Projects) if Projects else "(nenhum registrado)"

            print(f"❌ Projeto '{project_name}' não registrado. Disponíveis: {Available}")
            exit(1)


    def _load_registry(self):

        if not os.path.isfile(self.Registry_file):

            return {"Projects": {}}

        with open(self.Registry_file, "r", encoding = "utf-8") as handle:

            return json.load(handle)


    def _load_config(self):

        if not os.path.isfile(self.Config_file):

            return {"Projects": {}}

        with open(self.Config_file, "r", encoding = "utf-8") as handle:

            return json.load(handle)


    def resolve(self, project_name, key):
        """Valor efetivo (override salvo ou default) de uma chave, pra um projeto. Usado por
        Build_box.py pra resolver os paths dos scripts sem duplicar a leitura do config."""

        Overrides = self._load_config().get("Projects", {}).get(project_name, {})

        return Overrides.get(key, self.Defaults.get(key))


    def _save_config(self, config):

        os.makedirs(os.path.dirname(self.Config_file), exist_ok = True)

        with open(self.Config_file, "w", encoding = "utf-8") as handle:

            json.dump(config, handle, indent = 4, ensure_ascii = False)
            handle.write("\n")


    def _show(self, project_name):

        Overrides = self._load_config().get("Projects", {}).get(project_name, {})

        print(f"\n⚙️  Config — {project_name}\n")

        for Key, Default in self.Defaults.items():

            if Key in Overrides:

                print(f"   🔧 {Key:<20} {Overrides[Key]}  (override)")

            else:

                print(f"   📎 {Key:<20} {Default}  (padrão)")

        print()
