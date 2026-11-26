from datetime import datetime, timezone
import json
from pathlib import Path

from .base import Adapter


def extrair_limites(line):
    try:
        data = json.loads(line)
    except (TypeError, json.JSONDecodeError):
        return None
    payload = data.get('payload', data)
    info = payload.get('info', {}) if isinstance(payload, dict) else {}
    rates = info.get('rate_limits') or (payload.get('rate_limits') if isinstance(payload, dict) else None)
    if not isinstance(rates, dict):
        return None
    output = {}
    for key, label in [('primary', 'sessao'), ('secondary', 'semanal')]:
        value = rates.get(key)
        if not isinstance(value, dict):
            continue
        pct = value.get('used_percent', value.get('used_percentage'))
        reset = value.get('resets_at', value.get('reset_at'))
        if isinstance(pct, (int, float)) and not isinstance(pct, bool):
            if isinstance(reset, (int, float)):
                try:
                    reset = datetime.fromtimestamp(reset, timezone.utc).isoformat()
                except (OverflowError, OSError, ValueError):
                    reset = None
            output[label] = {'pct': max(0, min(100, float(pct))), 'reinicia_em': reset}
    return output or None


class CodexQuotaAdapter(Adapter):
    def __init__(self, root=None):
        super().__init__('codex_quota', 30, timeout_s=5)
        self.root = Path(root) if root else Path.home() / '.codex' / 'sessions'
        self._offsets = {}
        self._latest = None
        self._updated = None

    def detalhe(self, id='codex'):
        data = self.coletar()
        items = [{'nome': 'Sessão', **data['limites']['sessao']}] if data.get('limites', {}).get('sessao') else []
        if data.get('limites', {}).get('semanal'): items.append({'nome': 'Semanal', **data['limites']['semanal']})
        return {'id': id, 'nome': 'Codex', 'plano': None, 'grupos': [{'titulo': 'Limites do plano', 'itens': items}]}

    def coletar(self):
        if not self.root.exists():
            return self._resultado('sem_dados', {})
        for path in self.root.rglob('*.jsonl'):
            try:
                with path.open('rb') as stream:
                    stream.seek(self._offsets.get(path, 0))
                    while True:
                        raw = stream.readline()
                        if not raw:
                            break
                        found = extrair_limites(raw.decode('utf-8', errors='replace'))
                        if found:
                            self._latest = found
                            self._updated = datetime.now(timezone.utc).isoformat()
                    self._offsets[path] = stream.tell()
            except OSError:
                continue
        if not self._latest:
            return self._resultado('sem_dados', {})
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(self._updated)).total_seconds()
        return self._resultado('ok' if age <= 900 else 'velho', self._latest)

    @staticmethod
    def _resultado(estado, limites):
        sessao = limites.get('sessao', {})
        provedor = {'id': 'codex', 'nome': 'Codex', 'plano': None, 'rotulo': 'Janela de sessão', 'pct': sessao.get('pct'), 'estado': estado}
        return {'estado': estado, 'limites': limites, 'provedores': [provedor]}
