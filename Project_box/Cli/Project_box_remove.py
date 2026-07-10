from Project_box.Cli.Project_box_install import ProjectBoxInstaller
from Project_box.Build.Terminal.Animated_terminal import blinky_blinky_input
from Project_box.Terminal.Caller import Pull
from Project_box.Terminal.Entrypoint import run_trigger
import argparse


_NUMBER_EMOJIS = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]


class ProjectBoxRemover(ProjectBoxInstaller):

    def run(self, args=None):

        parser = argparse.ArgumentParser(description = "Remove um projeto do registry do Project_box.")
        parser.add_argument("name", nargs = "?", default = None, help = "Nome do projeto a remover.")
        parsed = parser.parse_args(args)

        registry = self._load_registry()
        projects = registry.setdefault("Projects", {})

        if not projects:
            print("💭 Nenhum projeto registrado.")
            return

        name = parsed.name or self._interactive_select(projects)

        if name not in projects:
            print(f"❌ Projeto '{name}' não encontrado. Disponíveis: {', '.join(projects)}")
            exit(1)

        del projects[name]
        print(f"🗑️  Projeto '{name}' removido do registry.")

        self._save_registry(registry)
        self._sync_activators(projects)

        print(f"\n✅ Registry atualizado ({len(projects)} projeto(s)).")


    def _interactive_select(self, projects):

        names = list(projects)

        print("📇 Projetos registrados:\n")

        for i, name in enumerate(names):
            emoji = _NUMBER_EMOJIS[i] if i < len(_NUMBER_EMOJIS) else f"[{i + 1}]"
            print(f"  {emoji}  {name}")

        print()

        while True:
            choice = (blinky_blinky_input() or "").strip()
            if choice.isdigit():
                idx = int(choice) - 1
                if 0 <= idx < len(names):
                    return names[idx]
            print(f"❌ Opção inválida — digite um número entre 1 e {len(names)}.")



class Trigger(Pull):

    Trigger_class = ProjectBoxRemover



entrypoint = run_trigger(Trigger)
