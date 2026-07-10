# Dockerfile de exemplo — gerado por 'Project_box_cli Init' (Build/Containers/).
#
# 2 estágios nomeados (selecionáveis via `docker build --target <nome>` ou
# `target:` no compose — Dockerfile não suporta RUN/CMD condicional de verdade,
# então a escolha "dev-test vs. published" é feita por estágio, não por ARG):
#
#   dev-test  (default, testado) → auto-contido, só depende de python3 (imagem oficial)
#             + os próprios scripts de Build/ já copiados no scaffold pelo 'Init'.
#               RUN Workspace_setup.py --runner Docker → cria o venv da app em build-time
#               CMD Startup.sh                         → resolve o venv e roda Server.py em run-time
#               (Startup.sh é o supervisor de boot — ver comentários no próprio arquivo)
#
#   published (documentado, AINDA NÃO TESTÁVEL — a CLI ainda não está publicada em
#             nenhum índice/registry) → clona e builda a própria Project_box_CLI dentro
#             do container e usa ela pra rodar Build_python_robot/Server_robot.
#
# Ambos os estágios usam tini como ENTRYPOINT (PID 1 real — reaping de zumbis + repasse
# correto de SIGTERM/SIGINT), com o CMD do estágio rodando como filho direto do tini.

FROM python:3.13-slim AS dev-test

ARG Project_Name=project

ENV Project_Home=/Project
ENV Project_Name=${Project_Name}
ENV Application_Home=${Project_Home}/Code/${Project_Name}
ENV Languages_Home=${Project_Home}/Languages
ENV Logs_Home=${Project_Home}/Logs
ENV PYTHONPATH=${Application_Home}
ENV PYTHONUNBUFFERED=1
ENV Application_Environment=Docker
#    └── 📝 Passada para o Server.py e para o Startup.sh — chaveia o supervisor de boot
#        (Docker) vs. execução local direta em foreground (fora do container)

RUN apt-get update && \
    apt-get install -y --no-install-recommends tini && \
    rm -rf /var/lib/apt/lists/*
#    └── 📦 Tini = PID 1 real do container — reaping de zumbis + repasse de sinais pro supervisor de boot

RUN mkdir -p ${Languages_Home} ${Logs_Home}

WORKDIR ${Application_Home}
COPY . ${Application_Home}

RUN python3 Build/Languages/Workspace_setup.py --runner Docker

RUN chmod +x Build/Server/Startup.sh

ENTRYPOINT ["/usr/bin/tini", "--"]
#    └── ⚙️ Tini vira o PID 1 — Startup.sh (via CMD abaixo) é filho direto dele
CMD ["bash", "Build/Server/Startup.sh"]
#    └── ⚙️ Boot de runtime — Startup.sh resolve o venv (busca Languages/ sem depender da CLI),
#        sobe o Server.py em background e vira o supervisor de boot (sobrevive a crash do Server.py)


# ─── published (documentado, não testado) ──────────────────────────────────────

FROM python:3.13-slim AS published

ARG Project_Name=project

ENV Project_Home=/Project
ENV Project_Name=${Project_Name}
ENV Application_Home=${Project_Home}/Code/${Project_Name}
ENV Languages_Home=${Project_Home}/Languages
ENV Logs_Home=${Project_Home}/Logs
ENV PYTHONPATH=${Application_Home}
ENV PYTHONUNBUFFERED=1
ENV Application_Environment=Docker
#    └── 📝 Passada para o Server.py e para o Startup.sh — chaveia o supervisor de boot
#        (Docker) vs. execução local direta em foreground (fora do container)

RUN apt-get update && \
    apt-get install -y --no-install-recommends tini && \
    rm -rf /var/lib/apt/lists/*
#    └── 📦 Tini = PID 1 real do container — reaping de zumbis + repasse de sinais pro supervisor de boot

RUN mkdir -p ${Languages_Home} ${Logs_Home}

WORKDIR ${Application_Home}
COPY . ${Application_Home}

RUN git clone <url-do-repo-Project_box_CLI> /opt/project-box-cli \
    && make -C /opt/project-box-cli Forge_box \
    && Project_box_cli ${Project_Name} Build_python_robot

ENTRYPOINT ["/usr/bin/tini", "--"]
#    └── ⚙️ Tini vira o PID 1 — a CLI (via CMD abaixo) é filha direta dele
CMD ["sh", "-c", "exec Project_box_cli \"$Project_Name\" Server_robot"]
#    └── ⚙️ Boot de runtime — "sh -c ... exec" (não JSON-array puro) porque só assim o Docker
#        expande $Project_Name; exec evita processo sh extra. A CLI resolve o projeto e dá
#        exec (via os.execvp, sem criar processo extra) em Build/Server/Startup.sh, que sobe
#        o Server.py em background e vira o supervisor de boot (sobrevive a crash do Server.py).

