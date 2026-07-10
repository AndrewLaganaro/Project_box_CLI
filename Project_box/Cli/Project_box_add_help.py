import os
import json
import argparse
import tempfile
import subprocess



class ProjectBoxAddHelp:

    def __init__(self):

        _cfg = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))
        self.Resume_file   = os.path.join(_cfg, "Project_box_cli", "Resources", "User_config", "Projects_resume.json")
        self.Registry_file = os.path.join(_cfg, "Project_box_cli", "Resources", "User_config", "project_lookup.json")


    def run(self, project_name, args = None):

        self._validate_project(project_name)
        Parsed = self._parse_args(args)

        Resume   = self._load_resume()
        Existing = Resume.get(project_name)

        Text = self._read_file(Parsed.file) if Parsed.file else self._edit_with_nano(Existing)

        Resume[project_name] = Text
        self._save_resume(Resume)

        Action = "atualizado" if Existing else "salvo"

        print(f"\n✅ Help do projeto '{project_name}' {Action} com sucesso!")
        print(f"📁 {self.Resume_file}\n")


    def _parse_args(self, args = None):

        Cli_call = argparse.ArgumentParser(description = "Adiciona ou edita o resumo/help de um projeto.")

        Group = Cli_call.add_mutually_exclusive_group(required = True)
        Group.add_argument("--type", action = "store_true", help = "Abre o nano para digitar/editar o conteúdo.")
        Group.add_argument("--file", metavar = "<path>", help = "Caminho de um .txt ou .md com o conteúdo do help.")

        return Cli_call.parse_args(args)


    def _validate_project(self, project_name):

        Projects = {}

        if os.path.isfile(self.Registry_file):

            with open(self.Registry_file, "r", encoding = "utf-8") as handle:
                Projects = json.load(handle).get("Projects", {})

        if project_name not in Projects:

            print(f"❌ Projeto '{project_name}' não registrado. Disponíveis: {', '.join(Projects) or '(nenhum)'}")

            exit(1)


    def _load_resume(self):

        if not os.path.isfile(self.Resume_file):
            return {}

        with open(self.Resume_file, "r", encoding = "utf-8") as handle:
            return json.load(handle)


    def _save_resume(self, resume):

        os.makedirs(os.path.dirname(self.Resume_file), exist_ok = True)

        with open(self.Resume_file, "w", encoding = "utf-8") as handle:

            json.dump(resume, handle, indent = 4, ensure_ascii = False)
            handle.write("\n")


    def _read_file(self, path):

        Path = os.path.abspath(path)

        if not os.path.isfile(Path):

            print(f"❌ Arquivo não encontrado: {Path}")

            exit(1)

        with open(Path, "r", encoding = "utf-8") as handle:
            return handle.read().strip()


    def _edit_with_nano(self, existing_text):

        fd, Tmp_path = tempfile.mkstemp(suffix = ".md")
        os.close(fd)

        try:

            if existing_text:

                with open(Tmp_path, "w", encoding = "utf-8") as handle:
                    handle.write(existing_text)

            subprocess.run(["nano", Tmp_path])

            with open(Tmp_path, "r", encoding = "utf-8") as handle:
                Text = handle.read().strip()

        finally:

            os.remove(Tmp_path)

        if not Text:

            print("⚠️  Conteúdo vazio — nada foi salvo.")

            exit(1)

        return Text
