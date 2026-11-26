from .base import Adapter


class AntigravityQuotaAdapter(Adapter):
    def __init__(self):
        super().__init__('agy_quota', 30, timeout_s=2)

    def coletar(self):
        return {'estado': 'sem_dados', 'limites': [], 'mensagem': 'A cota pode ser consultada no painel Settings do Antigravity; não há fonte local documentada.'}
