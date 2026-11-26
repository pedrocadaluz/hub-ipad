from datetime import datetime, timezone
import json
from pathlib import Path

from .base import Adapter


class ClaudeQuotaAdapter(Adapter):
    def __init__(self, path=None):
        super().__init__('claude_quota', 30, timeout_s=2)
        self.path = Path(path) if path else Path.home() / '.claude' / 'hub-rate-limits.json'

    def detalhe(self, id='claude'):
        data = self._ler()
        if data.get('estado') != 'ok': return {'id': id, 'nome': 'Claude Code', 'plano': None, 'grupos': []}
        return {'id': id, 'nome': 'Claude Code', 'plano': None, 'grupos': [{'titulo': 'Limites do plano', 'itens': [{'nome': item.get('nome'), 'pct': item.get('pct'), 'reinicia_em': item.get('reinicia_em')} for item in data.get('limites', [])]}]}

    def _ler(self):
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            updated = datetime.fromisoformat(data['atualizado_em'].replace('Z', '+00:00'))
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=timezone.utc)
            age = (datetime.now(timezone.utc) - updated).total_seconds()
            if age > 900:
                return {'estado': 'velho', 'limites': []}
            limits = data.get('limites')
            if not isinstance(limits, list) or not limits:
                return {'estado': 'sem_dados', 'limites': []}
            return {'estado': 'ok', 'limites': limits}
        except FileNotFoundError:
            return {'estado': 'sem_dados', 'limites': []}
        except (OSError, ValueError, KeyError, TypeError):
            return {'estado': 'sem_dados', 'limites': []}

    def coletar(self):
        data = self._ler()
        if data['estado'] != 'ok': return {'estado': data['estado'], 'provedores': []}
        return {'estado': 'ok', 'provedores': [
            {'id': 'claude', 'nome': 'Claude Code', 'plano': None, 'rotulo': item.get('rotulo') or item.get('nome'), 'pct': item.get('pct'), 'estado': 'ok'}
            for item in data['limites']
        ]}
