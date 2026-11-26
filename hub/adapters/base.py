from collections import deque
import os


class Adapter:
    def __init__(self, id: str, intervalo_s: float, timeout_s: float = 5, remoto: bool = False):
        self.id = id
        self.intervalo_s = intervalo_s
        self.timeout_s = timeout_s
        self.remoto = remoto

    def coletar(self) -> dict:
        raise NotImplementedError
