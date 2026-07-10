"""Pipeline_service_example.py — exemplo mínimo gerado por 'Project_box_cli Init Repo --setup',
copiado para <projeto>/Services/Pipeline_service.py.

Replica a INTERFACE completa de um pipeline de dados medallion (6 stages: 0-5), mas com
operações dummy/pandas simples — nunca falha, aceita todas as flags (--mode, --stage, --reload,
--concurrency, --specs em todos os formatos aceitos). Serve pra provar 'Build_data' de ponta a
ponta sem precisar de dados reais. Troque pelo pipeline real do seu projeto (ver Config --set
Pipeline_service_path=... se quiser apontar pra outro arquivo/local).

CLI: python Services/Pipeline_service.py --mode <train|prod> [--stage N] [--reload]
     [--concurrency N] [--specs <...>]
"""

import argparse
import json
from pathlib import Path

import pandas as pd


def _parse_specs_arg(raw: str):
    """Desembrulha --specs em (specs, dt_from, dt_to). Aceita 3 formatos:
      1. Lista JSON simples de itens:         '["A", "B"]'
      2. Objeto JSON com filtro + intervalo:  '{"filter": ["A"], "date-range": ["06/2026","07/2026"]}'
      3. Path pra um arquivo .json contendo qualquer um dos formatos acima.
    """

    Path_arg = Path(raw)
    Text     = Path_arg.read_text(encoding = "utf-8") if Path_arg.is_file() else raw
    Payload  = json.loads(Text)

    if isinstance(Payload, list):

        return Payload, None, None

    Date_range = Payload.get("date-range")

    return (
        Payload.get("filter"),
        Date_range[0] if Date_range else None,
        Date_range[1] if Date_range else None,
    )


# 🟨 Service


class PipelineServiceExample:
    """⚙️ Exemplo dummy de pipeline de dados (medallion, 6 stages) — cada stage faz uma
    operação trivial com pandas só pra provar que roda de ponta a ponta, nunca falha.

    Stage 0-3: sempre rodam (train e prod).
    Stage 4-5: só fora de --mode train (stage 5 nunca implícito, exige --specs).
    """

    def __init__(self, train_mode, re_load = False, stage = None, concurrency = 30, specs = None, dt_from = None, dt_to = None):

        self._train_mode  = train_mode
        self._re_load     = re_load
        self._stage       = stage
        self._concurrency = concurrency
        self._specs       = specs
        self._dt_from     = dt_from
        self._dt_to       = dt_to


    def start(self):
        """🪛⚙️ Executa stages 0→4 (default) ou stage específico via --stage N."""

        Run_default = self._stage is None

        if Run_default or self._stage == 0:
            self._stage_0()

        if Run_default or self._stage == 1:
            self._stage_1()

        if Run_default or self._stage == 2:
            self._stage_2()

        if Run_default or self._stage == 3:
            self._stage_3()

        if not self._train_mode:

            if Run_default or self._stage == 4:
                self._stage_4()

            if self._stage == 5:                 # nunca implícito

                self._stage_5()


    def _dummy_frame(self, label):

        return pd.DataFrame({"item": [f"{label}_1", f"{label}_2"], "value": [1, 2]})


    def _stage_0(self):
        """🪛🔩 Stage 0 — cópia dos labels brutos (dummy)."""

        Df = self._dummy_frame("labels_raw")

        print(f"[Stage 0] cópia de labels brutos (reload={self._re_load})\n{Df}\n")


    def _stage_1(self):
        """🪛🔩 Stage 1 — tratamento de labels (dummy)."""

        Df = self._dummy_frame("labels_treated")

        print(f"[Stage 1] tratamento de labels\n{Df}\n")


    def _stage_2(self):
        """🪛🔩 Stage 2 — concat de arquivos raw (dummy)."""

        Df = self._dummy_frame("raw_concat")

        print(f"[Stage 2] concat raw → bronze\n{Df}\n")


    def _stage_3(self):
        """🪛🔩 Stage 3 — fusão raw + labels (dummy)."""

        Df = self._dummy_frame("fused")

        print(f"[Stage 3] fusão raw+labels → silver (mode={'train' if self._train_mode else 'prod'})\n{Df}\n")


    def _stage_4(self):
        """🪛🔩 Stage 4 — agregações → banco/gold (dummy, no-op em train)."""

        Df = self._dummy_frame("agg")

        print(f"[Stage 4] agregação → gold\n{Df}\n")


    def _stage_5(self):
        """🪛🔩 Stage 5 — summaries (dummy, requer --specs; nunca implícito)."""

        Df = self._dummy_frame("summary")

        print(f"[Stage 5] summaries (concurrency={self._concurrency}, specs={self._specs}, "
              f"date_range=({self._dt_from}, {self._dt_to}))\n{Df}\n")


if __name__ == "__main__":

    Parser = argparse.ArgumentParser(
        description = (
            "Pipeline de dados de exemplo (medallion, dummy): labels → raw → fused → agg → summaries\n"
            "  Stages 0→4 são executados por padrão (--mode prod sem --stage).\n"
            "  Stage 5 NUNCA é executado implicitamente — use --stage 5 --specs '[...]'."
        )
    )

    Parser.add_argument("--mode", choices = ["train", "prod"], required = True,
                         help = "train → stages 0→3 apenas | prod → stages 0→4 (stage 5 só com --stage 5).")

    Parser.add_argument("--stage", type = int, default = None,
                         help = "Roda apenas o stage N (0-5). Sem --stage: roda 0→4. Stage 5 requer --specs.")

    Parser.add_argument("--reload", action = "store_true",
                         help = "Ignora cache do stage indicado e reprocessa do zero (dummy: só afeta o log).")

    Parser.add_argument("--concurrency", type = int, default = 30,
                         help = "Paralelismo dummy pro stage 5 (default: 30).")

    Parser.add_argument("--specs", type = str, default = None,
                         help = "Stage 5 (obrigatório com --stage 5). Aceita lista JSON, objeto "
                                "{filter,date-range} ou path pra um .json com qualquer um dos formatos.")

    Args = Parser.parse_args()

    if Args.stage == 5 and not Args.specs:

        Parser.error("--stage 5 requer --specs. Ex: --specs '[\"item_1\",\"item_2\"]'")

    Specs, Dt_from, Dt_to = _parse_specs_arg(Args.specs) if Args.specs else (None, None, None)

    PipelineServiceExample(
        train_mode  = (Args.mode == "train"),
        re_load     = Args.reload,
        stage       = Args.stage,
        concurrency = Args.concurrency,
        specs       = Specs,
        dt_from     = Dt_from,
        dt_to       = Dt_to,
    ).start()
