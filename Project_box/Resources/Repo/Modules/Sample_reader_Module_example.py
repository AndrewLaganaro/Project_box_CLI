# 🟦 Module


class SampleReaderModule:
    '''
    ⚙️ Módulo de exemplo (dummy) — simula a leitura de um dado de origem.

    Self-contained: nunca chama outros Modules, Routines ou Services (regra da
    camada Funcional — ver Services_Architecture.md).
    '''

    # 🪛⚙️
    def run(self) -> dict:

        return {"source": "dummy", "records": [1, 2, 3]}
