#!/usr/bin/env bash
# ============================================================================
#  Startup.sh — resolve o venv da app buscando Languages/ 1 ou 2 níveis acima do
#  WORKDIR — mesma busca de Build_box._venv_path_emit, SEM depender da CLI instalada
#  dentro do container. Comportamento chaveado por Application_Environment (ENV do
#  Dockerfile, ausente numa execução local direta deste script fora do container):
#    Docker → supervisor de boot: CMD do estágio `dev-test` roda este script direto,
#             como filho do tini; sobe o Server.py em BACKGROUND e permanece de pé —
#             mesmo se o Server.py crashar, o container segue ativo pra respawn manual.
#    Local  → roda em FOREGROUND (exec puro) — Ctrl+C mata na hora, sem tail -f pendurado.
#  No estágio `published`, quem roda este script é a CLI (Server_robot -> _boot_server,
#  via os.execvp) — Local de dev "oficial" usa: Project_box_cli <Projeto> Server_local -> Local_Server.py
# ============================================================================
set -e

Venv=""
for levels in 1 2; do
    Candidate="$(printf '../%.0s' $(seq 1 "$levels"))Languages"
    if [ -d "$Candidate" ]; then
        Venv="$(cd "$Candidate" && pwd)/Linux/Python/${Project_Name}_env"
        break
    fi
done

if [ -z "$Venv" ] || [ ! -x "$Venv/bin/python" ]; then
    echo "❌ Python do App venv não encontrado — rode antes: Project_box_cli ${Project_Name} Build_python_robot"
    exit 1
fi

if [ "$Application_Environment" = "Docker" ]; then
    # --- Docker: supervisor de boot (tini é o PID 1 real; este script é o filho direto dele) ---
    "$Venv/bin/python" Server.py &
    #    └── 🚀 Sobe o Server.py em background — sem exec aqui de propósito: se ele cair,
    #        este supervisor (não o Server.py) é quem seria o PID 1, então continua vivo
    SERVER_PID=$!

    trap 'kill -TERM "$SERVER_PID" 2>/dev/null' TERM INT
    #    └── 🔔 Repassa SIGTERM/SIGINT (docker stop) pro Server.py — shutdown gracioso

    wait "$SERVER_PID"
    #    └── ⏸️ Bloqueia aqui enquanto o Server.py roda; libera quando ele sair (crash ou stop)

    echo "⚠️  Server.py (PID $SERVER_PID) encerrou — container segue ativo; suba outro server se necessário"
    tail -f /dev/null
    #    └── 🩹 Mantém o container de pé (sem restart automático) — intervenção manual via docker exec
else
    # --- Local: execução direta em foreground — sem supervisor, Ctrl+C mata na hora ---
    exec "$Venv/bin/python" Server.py
fi
