from Modules.Sample_formatter_Module import SampleFormatterModule
from Modules.Sample_notifier_Module import SampleNotifierModule


# 🟧 Routine


class SampleReportRoutine:
    '''
    ⚙️ Routine de exemplo (dummy) — orquestra a formatação de um resumo e o disparo de uma notificação.

    Gerencia 2 Modules: SampleFormatterModule (formatação) e SampleNotifierModule (notificação).
    Nunca chama outra Routine — o resultado sobe pro Service que a chamou.
    '''

    def __init__(self):
        # 🪛
        self._formatter = SampleFormatterModule()
        self._notifier  = SampleNotifierModule()

    # 🪛⚙️
    def run(self, data: dict) -> str:

        Summary = self._formatter.run(data)

        self._notifier.run(Summary)

        return Summary
