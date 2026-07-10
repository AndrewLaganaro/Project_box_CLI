"""Docker launcher — build ou run via docker compose.

Build: constrói a imagem limpa, sem credenciais (nenhum ARG de config no Dockerfile).
Run:   sobe o container injetando credenciais em runtime via --env-file temporário.

Usage:
    python Build/Server/Docker_Server.py --action build
    python Build/Server/Docker_Server.py --action run --Env Dev
    python Build/Server/Docker_Server.py --action run --Env Prod
"""

import argparse
import configparser
import json
import os
import shutil
import subprocess
import tempfile
import tomllib
from pathlib import Path

from Project_box.Build.Terminal.Animated_terminal import blinky_blinky_input

import yaml


CONFIG_FILE      = Path("Environment/Config_docker.json")
COMPOSE_FILE     = "Build/Containers/Docker-compose-application.yaml"
DATASETS_BUCKET  = Path("Datasets/Bucket")

# mount_mode (Config_docker.json [Host]): controla se traduzimos paths p/ /mnt/<drive>.
#   wsl | merged_symlink → Docker Desktop não enxerga o bind/symlink do WSL → TRADUZ.
#   native | merged       → Docker enxerga o path direto → SEM tradução.
#   ausente               → auto (legado): tenta traduzir, com fallback se não houver wslpath.
TRANSLATE_MODES  = {"wsl", "merged_symlink"}

PROJECT_TOML     = Path("Project.toml")


def _config_override(key: str, default: str) -> str:
    """Lê override de `key` em project_config.json (Project_box_cli) pro projeto atual.

    Fallback silencioso pro default se: arquivo ausente, projeto nunca rodou
    'Project_box Config' pra essa chave, ou qualquer erro de leitura/parse —
    script continua funcionando igual hoje pra quem nunca configurou nada."""
    try:
        cfg_dir  = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))
        cfg_file = os.path.join(cfg_dir, "Project_box_cli", "Resources", "User_config", "project_config.json")
        with open(cfg_file, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data.get("Projects", {}).get(_project_name(), {}).get(key, default)
    except Exception:
        return default


def _compose_file_path() -> str:
    """Path do compose file — override via 'Project_box_cli <projeto> Config --set Compose_path=...'."""
    return _config_override("Compose_path", "Build/Containers/Docker-compose-application.yaml")


def _project_name() -> str:
    """Lê Project.toml [Project].Name — injetado como build-arg Project_Name no Dockerfile.

    Fonte única do nome do projeto no build: sem hardcode no Dockerfile/compose.
    Fallback vazio se o campo não existir (compose usa seu próprio default via ':-')."""
    try:
        data = tomllib.loads(PROJECT_TOML.read_text(encoding="utf-8"))
        return data["Project"]["Name"]
    except Exception:
        return ""


def _image_strip_lists() -> tuple[str, str]:
    """Lê Project.toml [Build_stage] e devolve (Prod_strip, Dev_only) separados por espaço.

    Fonte única das pastas removidas no slim da imagem: o Dockerfile não hardcoda
    nada — recebe as listas como build-args (Strip_paths/Strip_dev_paths) e faz `rm -rf`.
    Paths relativos à raiz do projeto (= WORKDIR /Project/Code no container). Listas
    vazias quando a seção não existe → build vira no-op (imagem maior, mas funciona)."""
    try:
        data = tomllib.loads(PROJECT_TOML.read_text(encoding="utf-8"))
    except Exception:
        return "", ""
    stage = data.get("Build_stage", {})
    prod  = " ".join(stage.get("Prod_strip", []))
    dev   = " ".join(stage.get("Dev_only", []))
    return prod, dev


def _mount_mode() -> str | None:
    """Lê o mount_mode do Config_docker.json. None = chave ausente (auto/legado)."""
    try:
        cfg = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None
    return cfg.get("mount_mode")


def _translate_enabled() -> bool:
    """True quando devemos traduzir paths p/ /mnt/<drive>. 2 branches a partir do mount_mode."""
    mode = _mount_mode()
    if mode is None:
        return True            # auto/legado: comportamento anterior (tenta traduzir)
    return mode in TRANSLATE_MODES

    # Roda como project_box (USER do Dockerfile, uid 1000). O share real /mnt/c (drvfs)
    # vem como uid=1000, então não-root escreve em Logs/Datasets normalmente.
    # OBS: a causa raiz do bug de logs/SQLite NÃO era permissão de 9p — era o Docker
    # Desktop montar um diretório phantom vazio por não enxergar o `mount --bind` do WSL.
    # O fix real está no launcher (Docker_Server.docker_compose_file): aponta o compose
    # para sua forma /mnt/<drive>, fazendo os volumes resolverem no share real.
    # logs_dev vem absoluto via symlink de host (mount Windows) — traduz pro /mnt/<drive> real
    # senão o bind de Logs cai no phantom dir (sem reflexo no host, sem permissão)

def _to_mnt_path(abs_path: Path) -> str | None:
    """Converte um path absoluto do WSL para sua forma /mnt/<drive> real.

    Contexto WSL: este repo é acessado via symlink + `mount --bind` de uma pasta do
    Windows (/mnt/<drive>), criado no namespace de mount do login/systemd do WSL. O
    daemon do Docker Desktop NÃO enxerga esse bind — ao montar volumes por esse
    caminho ele cai num diretório *phantom* vazio no ext4 da VM: sem os .db de
    Datasets/Hosted (SQLite quebra: "unable to open database file"), Logs sem
    permissão/sem reflexo no host e Log_checker.py ausente.

    Traduzindo o path para /mnt/<drive> (via wslpath), o bind passa a apontar para o
    share nativo que o Docker Desktop compartilha — onde os arquivos existem de
    verdade e o locking do SQLite funciona. Devolve None se não der para traduzir
    (sem wslpath, ou alvo /mnt/<drive> inexistente)."""
    if not shutil.which("wslpath"):
        return None
    try:
        win = subprocess.check_output(["wslpath", "-w", str(abs_path)], text=True).strip()
    except Exception:
        return None
    # Ex.: C:\a\b -> /mnt/c/a/b
    if len(win) >= 2 and win[1] == ":":
        drive = win[0].lower()
        rest  = win[2:].lstrip("\\").replace("\\", "/")
        mnt   = f"/mnt/{drive}/{rest}"
        if Path(mnt).exists():
            return mnt
    return None


def to_docker_host_path(path: str) -> str:
    """Bind-mount source que o daemon do Docker Desktop resolve corretamente.

    Aplica a tradução /mnt/<drive> de `_to_mnt_path` a um path de config (ex.: o
    `logs_dev`, que vem absoluto e atravessa um symlink de host Windows). String vazia
    passa direto — deixa o fallback do compose agir. Fora do WSL, devolve o path
    resolvido sem alteração."""
    if not path:
        return path
    abs_path = Path(path).resolve()
    if not _translate_enabled():
        return str(abs_path)
    return _to_mnt_path(abs_path) or str(abs_path)


def docker_compose_file() -> str:
    """Caminho do compose file que o daemon do Docker Desktop consegue resolver.

    Apontando o `docker compose -f` para o compose na sua forma /mnt/<drive>, TODOS
    os paths relativos do compose (volumes e build context) passam a resolver no
    share real — não no phantom dir. Ver `_to_mnt_path` para o porquê."""
    abs_compose = Path(_compose_file_path()).resolve()
    if not _translate_enabled():
        return str(abs_compose)
    return _to_mnt_path(abs_compose) or str(abs_compose)

TEMPLATE = """\
# Gerado por Docker_Server.py — temporário, não persiste em disco
# run_env: {run_env}

HOST={host}
PORT={port}
LOG_LEVEL={log_level}
MODEL={model}
AGENT_NAME={agent_name}
LLM_API_URL={llm_api_url}
LLM_API_KEY={llm_api_key}
MAX_TOKENS={max_tokens}
RUN_ENV={run_env}
LANGGRAPH_HISTORY={langgraph_history}
A2A_TARGETS={a2a_targets}
DB_PATH={db_path}
DB_TABLE={db_table}
LOGS_DEV={logs_dev}
HF_TOKEN={hf_token}
"""


def get_env(config_dict_source: dict, run_env: str) -> dict:
    env_block   = config_dict_source.get("environments", {}).get(run_env, {})
    current_env = {**config_dict_source, **env_block, "run_env": run_env}
    current_env.pop("environments", None)
    return current_env


def build_env_content(full_config_dict: dict) -> str:
    a2a = full_config_dict["a2a_targets"]
    return TEMPLATE.format(
        host           = full_config_dict["host"],
        port           = full_config_dict["port"],
        log_level      = full_config_dict.get("log_level", "INFO"),
        model          = full_config_dict["model"],
        agent_name     = full_config_dict.get("agent_name", full_config_dict["model"]),
        llm_api_url    = full_config_dict["llm_api_url"],
        llm_api_key    = full_config_dict["llm_api_key"],
        max_tokens     = full_config_dict["max_tokens"],
        run_env        = full_config_dict["run_env"],
        langgraph_history = full_config_dict["langgraph_history"],
        a2a_targets    = json.dumps(a2a) if isinstance(a2a, dict) else a2a,
        db_path        = full_config_dict["db_path"],
        db_table       = full_config_dict["db_table"],
        logs_dev       = to_docker_host_path(full_config_dict.get("logs_dev", "")),
        hf_token       = full_config_dict.get("hf_token", ""),
    )


BUILD_TEMPLATE = """\
# Gerado por Docker_Server.py — placeholder de parse do compose no build, não persiste
# Valores descartáveis: apenas satisfazem o parser do compose, não entram na imagem

PORT=1000
LOGS_DEV=
"""


def build_env_placeholder(keep_dev: str, strip_paths: str, strip_dev_paths: str, project_name: str = "") -> str:
    """Env-file do build: placeholders p/ o parser do compose + build-args do slim.

    PORT/LOGS_DEV só satisfazem a interpolação do compose no build (não entram na imagem).
    KEEP_DEV_TOOLING/STRIP_PATHS/STRIP_DEV_PATHS viram build-args (ver compose build.args)
    e dirigem o `rm -rf` do Dockerfile a partir do Project.toml [Build_stage].
    PROJECT_NAME vem do Project.toml [Project].Name — sem hardcode no Dockerfile."""
    return (
        "# Gerado por Docker_Server.py — placeholder + build-args de slim (lidos do Project.toml)\n"
        "PORT=1000\n"
        "LOGS_DEV=\n"
        f"KEEP_DEV_TOOLING={keep_dev}\n"
        f"STRIP_PATHS={strip_paths}\n"
        f"STRIP_DEV_PATHS={strip_dev_paths}\n"
        f"PROJECT_NAME={project_name}\n"
    )


def build_image() -> None:
    """Constrói a imagem Docker. Sem credenciais — imagem limpa.

    O compose interpola ${PORT} ao parsear o YAML mesmo no build; um env-file
    temporário com valor descartável satisfaz o parser. Mesmo ciclo do run:
    delete=False + finally unlink (compatível Windows e Linux).
    """

    target = os.environ.get("DOCKER_TARGET", "dev_project")
    label  =    {"prod_project": "Imagem limpa de produção (sem dev tooling, server não-root)",
                "dev_project":  "Runtime + terminal de dev (sudo/zsh) — sobre a prod_project"}.get(target, target)

    print("🐳 [Docker_launch] build")
    print(f"   🎯 Camada-alvo: {target} — {label}")
    print("   🔒 Sem credenciais na imagem — env injetado só em runtime (make Run_docker).")
    print("   💡 Prod limpa: DOCKER_TARGET=prod_project make Build_docker\n")

    stop_existing_containers()

    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".env", dir="Environment/", delete=False, encoding="utf-8"
    )

    try:
        keep_dev     = "true" if target == "dev_project" else "false"
        strip_paths, strip_dev_paths = _image_strip_lists()
        project_name = _project_name()
        tmp.write(build_env_placeholder(keep_dev, strip_paths, strip_dev_paths, project_name))
        tmp.flush()
        tmp.close()

        # BUILDKIT_PROGRESS=plain → output linear, nada colapsa: os marcadores
        # 📦/🛠️ de cada camada (RUN echo no Dockerfile) ficam visíveis no log.
        subprocess.run(
            ["docker", "compose", "--env-file", tmp.name, "-f", docker_compose_file(), "build"],
            check=True,
            env={**os.environ, "BUILDKIT_PROGRESS": "plain"},
        )

        # Resumo fixo no rodapé (depois do output do BuildKit)
        print(f"\n✅ [Docker_launch] imagem construída — camada {target} ({label})")

    finally:
        os.unlink(tmp.name)


def stop_existing_containers() -> None:
    """Lê container_name do compose via pyyaml, cruza com containers existentes e derruba os que batem."""

    compose_data     = yaml.safe_load(Path(_compose_file_path()).read_text(encoding="utf-8"))
    names_in_compose = [
        svc.get("container_name")
        for svc in compose_data.get("services", {}).values()
        if svc.get("container_name")
    ]

    if not names_in_compose:
        return

    result = subprocess.run(
        ["docker", "ps", "-a", "--format", "{{.Names}}"],
        capture_output=True, text=True,
    )
    existing = set(result.stdout.splitlines())
    to_stop  = [n for n in names_in_compose if n in existing]

    if not to_stop:
        print("🐳 [Docker_launch] nenhum container anterior encontrado.")
        return

    print(f"🛑 [Docker_launch] containers detectados: {to_stop} — derrubando...")
    subprocess.run(["docker", "stop", *to_stop], check=False)
    subprocess.run(["docker", "rm",   *to_stop], check=False)
    print("✅ [Docker_launch] containers removidos.\n")


def run_container(run_env: str) -> None:
    """Sobe o container injetando credenciais em runtime via env-file temporário."""

    stop_existing_containers()

    config_dict_source = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    current_env        = get_env(config_dict_source, run_env)
    Docker_config_file = build_env_content(current_env)

    # delete=False + finally unlink: compatível com Windows e Linux
    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".env", dir="Environment/", delete=False, encoding="utf-8"
    )

    try:
        tmp.write(Docker_config_file)
        tmp.flush()
        tmp.close()

        print(f"🐳 [Docker_launch] run | 🌐 run_env={run_env} | 📄 env_file={tmp.name}")

        # -d: sobe destacado. O runtime é gerenciado pelo próprio dockerd, não pelo
        # processo Python — sem -d, o subprocess.run() fica preso streamando logs
        # até alguém matar o terminal, e um kill externo pula o finally abaixo,
        # deixando o env-file com credenciais reais (LLM_API_KEY, HF_TOKEN) no disco.
        subprocess.run(
            ["docker", "compose", "--env-file", tmp.name, "-f", docker_compose_file(), "up", "-d", "--force-recreate"],
            check=True,
        )

    finally:
        os.unlink(tmp.name)


def clean_experiments() -> None:
    """Limpa artefatos locais do projeto: containers + imagens + datasets.

    Para containers pelo nome primeiro (cobre órfãos de projetos renomeados),
    depois compose down --rmi all --volumes para remover imagens e volumes.
    Datasets locais são limpos respeitando o .cfg sentinel.
    """

    print("🗑️ [Clean] derrubando containers e imagens do projeto...")

    stop_existing_containers()

    tmp = tempfile.NamedTemporaryFile(
        mode="w", suffix=".env", dir="Environment/", delete=False, encoding="utf-8"
    )

    try:
        tmp.write(BUILD_TEMPLATE)
        tmp.flush()
        tmp.close()

        subprocess.run(
                ["docker", "compose", "--env-file", tmp.name, "-f", docker_compose_file(),
                "down", "--rmi", "all", "--volumes"],
            check=False,
        )

    finally:
        os.unlink(tmp.name)

    # Limpa os datasets que servem de bind-mount ao compose, preservando .cfg
    for bucket in ("Backend", "Frontend"):
        bucket_path = DATASETS_BUCKET / bucket
        if not bucket_path.exists():
            continue
        sentinel = bucket_path / ".cfg"
        if not sentinel.exists():
            print(f"⚠️  {bucket_path.resolve()} — .cfg ausente, pulando.")
            continue
        cfg = configparser.ConfigParser()
        cfg.optionxform = str  # preserva capitalização das chaves
        cfg.read(sentinel)
        if not cfg.getboolean("Folder", "Mvp_folder",       fallback=False) or \
           not cfg.getboolean("Folder", "Cleaning_allowed", fallback=False):
            print(f"⚠️  {bucket_path.resolve()} — .cfg sem autorização, pulando.")
            continue
        print(f"📁 Encontrada pasta: {bucket_path.resolve()}")
        print(f"🗑️  Limpando {bucket_path} ...")
        for item in bucket_path.iterdir():
            if item.name == ".cfg":
                continue
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()

    print("\n✅ [Clean] ambiente local limpo — containers, todas as imagens e datasets removidos.")


# ── menus interativos (UI fina) ──

_ENV_MENU     = {"1": "Prod", "2": "Dev"}
_CONFIRM_MENU = {"1": True,  "2": False}


def interactive_run() -> None:
    """Menu de seleção de ambiente para Run_docker (interativo)."""

    print("🐳 Run_docker — em qual ambiente subir o container?\n")
    print("  1️⃣  Prod  (banco de produção)")
    print("  2️⃣  Dev   (banco mock)\n")

    while True:

        choice = (blinky_blinky_input() or "").strip()
        env    = _ENV_MENU.get(choice)

        if env:
            break

        print("❌ Opção inválida — digite 1 (Dev) ou 2 (Prod).")

    print(f"\n🚀 Subindo container em {env}...\n")

    run_container(env)


def interactive_clean() -> None:
    """Menu de confirmação para Clean_experiments (interativo)."""

    print("🗑 Clean_experiments — limpa artefatos locais do projeto\n")
    print("  ⚠️  Aviso — Containers e todas as imagens do projeto serão removidos.")
    print("       Datasets locais (Backend + Frontend) também serão limpos.\n")
    print("  Tem certeza da sua ação?\n")
    print("  1️⃣  Sim")
    print("  2️⃣  Não\n")

    while True:

        choice    = (blinky_blinky_input() or "").strip()
        confirmed = _CONFIRM_MENU.get(choice)

        if confirmed is not None:
            break

        print("❌ Opção inválida — digite 1 (Sim) ou 2 (Não).")

    if not confirmed:
        print("\n🟡 Limpeza cancelada.\n")
        return

    print("\n🗑 Iniciando limpeza...\n")

    clean_experiments()


if __name__ == "__main__":

    parser = argparse.ArgumentParser(description="Docker build/run launcher.")
    parser.add_argument("--action", required=True, choices=["build", "run", "run_interactive", "clean", "clean_interactive"])
    parser.add_argument("--Env",    choices=["Dev", "Prod"])
    args = parser.parse_args()

    if args.action == "build":
        build_image()

    elif args.action == "run":
        if not args.Env:
            parser.error("--Env Dev ou --Env Prod é obrigatório para --action run")
        run_container(args.Env)

    elif args.action == "run_interactive":
        interactive_run()

    elif args.action == "clean":
        clean_experiments()

    elif args.action == "clean_interactive":
        interactive_clean()
