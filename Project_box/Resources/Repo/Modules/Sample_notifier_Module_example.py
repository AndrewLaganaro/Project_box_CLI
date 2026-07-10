# 🟦 Module


class SampleNotifierModule:
    '''
    ⚙️ Módulo de exemplo (dummy) — simula o envio de uma notificação (print local).

    Self-contained: nunca chama outros Modules, Routines ou Services.
    '''

    # 🪛⚙️
    def run(self, message: str) -> bool:

        print(f"🔔 [Sample_notifier] {message}")

        return True
