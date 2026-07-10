"""Local launcher — gêmeo local do Docker_Server.py.

Papel: ler o Config.json, achatar o bloco do run_env ativo e exportar tudo como
variável de ambiente, depois subir o Server.py com o python da venv. Assim o
Server.py tem um caminho único (`_config_from_env()`) — quem popula o os.environ
muda por contexto, mas o Server não bifurca:

    Local  → este script               (make Server_boot_local)
    Docker → compose/env-file          (Docker_Server.py → make Server_boot_robot)
    Azure  → plataforma (Container Apps / Key Vault)

Rodado pelo make com o python3 do sistema (só usa stdlib); o Server.py em si roda
com o python da venv, resolvido aqui (mesmo layout canônico do Startup.sh:
Code/, Languages/ e Logs/ no mesmo nível).

Usage:
    python Build/Server/Local_Server.py
    python Build/Server/Local_Server.py --env Prod   # override do run_env do Config.json
"""

import argparse
import json
import os
import platform
import subprocess
import sys
import tomllib
from pathlib import Path


# Build/Server/Local_Server.py é CLI-only (roda de dentro do pacote instalado) — o
# projeto-alvo é sempre o cwd do subprocess (Build_box.py._run já seta cwd=self.Root).
ROOT         = Path.cwd()
CONFIG_FILE  = ROOT / "Environment" / "Config.json"
PROJECT_TOML = ROOT / "Project.toml"

# Config.json (snake) → variável de ambiente que o _config_from_env do Server.py lê.
# logs_path → LOGS_HOME é o único que não é upper() direto (mantém o contrato do Server).
ENV_MAP = {"model":          "MODEL",
           "agent_name":    "AGENT_NAME",
           "llm_api_url":    "LLM_API_URL",
           "llm_api_key":    "LLM_API_KEY",
           "max_tokens":     "MAX_TOKENS",
           "host":           "HOST",
           "port":           "PORT",
           "a2a_targets":    "A2A_TARGETS",
           "langgraph_history": "LANGGRAPH_HISTORY",
           "run_env":        "RUN_ENV",
           "log_level":      "LOG_LEVEL",
           "logs_path":      "LOGS_HOME",
           "db_path":        "DB_PATH",
           "db_table":       "DB_TABLE"}


def _project_name() -> str:
    """Lê [Project].Name do Project.toml — usado no nome do venv (<Nome>_env).

    Fallback: nome da pasta do repo, se o Project.toml ainda não existir ou o
    campo estiver ausente.
    """

    try:
        data = tomllib.loads(PROJECT_TOML.read_text(encoding="utf-8"))
        name = data.get("Project", {}).get("Name")
        if name:
            return name
    except Exception:
        pass

    return ROOT.name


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


def flatten_config(config: dict, run_env: str) -> dict:
    """Achata o bloco do run_env ativo sobre o config raiz (mesma lógica do Docker_launch.get_env)."""

    env_block = config.get("environments", {}).get(run_env, {})
    flat      = {**config, **env_block, "run_env": run_env}
    flat.pop("environments", None)

    return flat


def resolve_venv_python() -> Path:
    """Python da venv no layout canônico: <Project>/Languages/{Linux|Windows}/Python/<Nome>_env."""

    os_subdir   = "Windows" if platform.system() == "Windows" else "Linux"
    env_name    = f"{_project_name()}_env"
    venv_dir    = ROOT.parent.parent / "Languages" / os_subdir / "Python" / env_name
    venv_python = venv_dir / ("Scripts/python.exe" if os_subdir == "Windows" else "bin/python")

    return venv_python


def build_environment(flat: dict) -> dict:
    """Copia o os.environ atual e injeta as chaves do config (JSON pra dict/list)."""

    env = os.environ.copy()

    for key, env_name in ENV_MAP.items():

        if key in flat and flat[key] is not None:

            value          = flat[key]
            env[env_name]  = json.dumps(value) if isinstance(value, (dict, list)) else str(value)

    return env


def main() -> None:

    parser = argparse.ArgumentParser(description="Local launcher do Server (Config.json → os.environ).")
    parser.add_argument("--env", choices=["Dev", "Prod"], help="Override do run_env do Config.json")
    args = parser.parse_args()

    config       = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    run_env      = args.env or config.get("run_env", "Prod")
    flat         = flatten_config(config, run_env)
    env          = build_environment(flat)
    venv_python  = resolve_venv_python()

    if not venv_python.exists():

        sys.exit(f"[Local_launch] venv não encontrada em {venv_python} — rode antes: make Build_python_local")

    print(f"[Local_launch] run_env={run_env} | tabela={flat.get('db_table', '?')} | python={venv_python}")

    # PYTHONPATH = root do repo (mesma responsabilidade de infra do Startup.sh);
    # cwd = root pra os paths relativos (langgraph_history, logs_path) resolverem certo.
    env["PYTHONPATH"] = str(ROOT)

    server_entry = _config_override("Server_entry", "Server.py")

    subprocess.run([str(venv_python), server_entry], cwd=str(ROOT), env=env, check=True)


if __name__ == "__main__":
    main()
