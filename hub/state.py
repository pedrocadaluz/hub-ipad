from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from threading import RLock
from typing import Any, Callable


@dataclass(frozen=True)
class Bloco:
    estado: str
    atualizado_em: str
    valor: Any
    ttl_s: float | None = None

    def para_dict(self) -> dict[str, Any]:
        return {'estado': self.estado, 'atualizado_em': self.atualizado_em, 'valor': self.valor}


class Store:
    def __init__(self, ttl_s: float = 15, clock: Callable[[], datetime] | None = None):
        self.ttl_s = ttl_s
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._blocos: dict[str, Bloco] = {}
        self._lock = RLock()

    def set(self, id: str, bloco: Bloco) -> None:
        with self._lock:
            self._blocos[id] = bloco

    def get(self, id: str) -> Bloco | None:
        with self._lock:
            return self._blocos.get(id)

    def snapshot(self) -> dict[str, dict[str, Any]]:
        now = self._clock()
        result: dict[str, dict[str, Any]] = {}
        with self._lock:
            entries = tuple(self._blocos.items())
        for key, bloco in entries:
            data = bloco.para_dict()
            try:
                updated = datetime.fromisoformat(bloco.atualizado_em.replace('Z', '+00:00'))
                if updated.tzinfo is None:
                    updated = updated.replace(tzinfo=timezone.utc)
                if (now - updated).total_seconds() > (bloco.ttl_s if bloco.ttl_s is not None else self.ttl_s) and data['estado'] == 'ok':
                    data['estado'] = 'velho'
            except (ValueError, TypeError):
                data['estado'] = 'velho'
            result[key] = data
        return result
