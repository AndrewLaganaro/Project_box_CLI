from Modules.Sample_reader_Module import SampleReaderModule
from Modules.Sample_writer_Module import SampleWriterModule


# 🟧 Routine


class SampleDataRoutine:
    '''
    ⚙️ Routine de exemplo (dummy) — orquestra uma leitura seguida de uma gravação simples.

    Gerencia 2 Modules: SampleReaderModule (leitura) e SampleWriterModule (gravação).
    Nunca chama outra Routine — o resultado sobe pro Service que a chamou.
    '''

    def __init__(self):
        # 🪛
        self._reader = SampleReaderModule()
        self._writer = SampleWriterModule()

    # 🪛⚙️
    def run(self) -> dict:

        Data = self._reader.run()

        self._writer.run(Data)

        return Data
