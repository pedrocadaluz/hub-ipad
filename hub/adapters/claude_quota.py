from datetime import datetime, timezone
import json
from pathlib import Path

from .base import Adapter


class ClaudeQuotaAdapter(Adapter):
    def __init__(self, path=None):
        super().__init__('cotas', 30, timeout_s=2)
        self.path = Path(path) if path else Path.home() / '.claude' / 'hub-rate-limits.json'

    def coletar(self):
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            updated = datetime.fromisoformat(data['atualizado_em'].replace('Z', '+00:00'))
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - updated).total_seconds()
            if age > 900:
                return {'estado': 'velho', 'provedores': []}
            limits = data.get('limites')
            if not isinstance(limits, list) or not limits:
                return {'estado': 'sem_dados', 'provedores': []}
            return {'estado': 'ok', 'provedores': [{'id': 'claude', 'nome': 'Claude Code', 'plano': None, **item, 'estado': 'ok'} for item in limits]}
        except FileNotFoundError:
            return {'estado': 'sem_dados', 'provedores': []}
        except (OSError, ValueError, KeyError, TypeError):
            return {'estado': 'sem_dados', 'provedores': []}
