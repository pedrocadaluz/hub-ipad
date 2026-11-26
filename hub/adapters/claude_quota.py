from datetime import datetime, timezone
import json
from pathlib import Path

from .shapes import objeto, registros
from .command_quota import ComandoQuotaAdapter, reset_expirado


def _iso_reset(value):
    return value if isinstance(value, str) else None


def analisar_claude(stdout):
    for line in stdout.splitlines():
        try: message = json.loads(line)
        except (ValueError, TypeError): continue
        if not isinstance(message, dict) or message.get('type') != 'control_response' or objeto(message.get('response')).get('request_id') != 'hub-usage':
            continue
        response = message.get('response', {}).get('response')
        if not isinstance(response, dict): return None
        limits = response.get('rate_limits') or {}
        if not isinstance(limits, dict): return None
        plan = response.get('subscription_type')
        plan = plan.capitalize() if isinstance(plan, str) and plan else None
        windows = []
        for key, label in (('five_hour', 'Sessão'), ('seven_day', 'Semanal')):
            row = limits.get(key)
            if isinstance(row, dict) and isinstance(row.get('utilization'), (int, float)):
                windows.append({'nome': label, 'pct': max(0, min(100, round(row['utilization']))), 'reinicia_em': _iso_reset(row.get('resets_at'))})
        models = []
        for row in registros(limits.get('model_scoped')):
            if isinstance(row, dict) and isinstance(row.get('utilization'), (int, float)):
                models.append({'titulo': str(row.get('display_name') or 'Modelo'), 'item': {'nome': 'Semanal', 'pct': max(0, min(100, round(row['utilization']))), 'reinicia_em': _iso_reset(row.get('resets_at'))}})
        if not models:
            for row in registros(limits.get('limits')):
                if isinstance(row, dict) and row.get('kind') == 'weekly_scoped' and isinstance(row.get('percent'), (int, float)):
                    scope = objeto(row.get('scope'))
                    model = objeto(scope.get('model')).get('display_name') or 'Modelo'
                    models.append({'titulo': str(model), 'item': {'nome': 'Semanal', 'pct': max(0, min(100, round(row['percent']))), 'reinicia_em': _iso_reset(row.get('resets_at'))}})
        if not windows and not models: return None
        return {'plano': plan, 'grupos': [{'titulo': 'Limites do plano', 'itens': windows}] + [{'titulo': model['titulo'], 'itens': [model['item']]} for model in models]}
    return None


class ClaudeQuotaAdapter(ComandoQuotaAdapter):
    REQUEST_ID = 'hub-usage'
    def __init__(self, path=None, initial_delay_s=0):
        super().__init__('claude_quota', 300, 30,
                         ['claude', '-p', '--input-format', 'stream-json', '--output-format', 'stream-json', '--verbose', '--no-session-persistence'],
                         analisar_claude, initial_delay_s)
        self.path = Path(path) if path else Path.home() / '.claude' / 'hub-rate-limits.json'

    def stdin(self):
        return json.dumps({'type': 'control_request', 'request_id': self.REQUEST_ID,
                           'request': {'subtype': 'get_usage', 'skip_behaviors': True}}) + '\n'

    @staticmethod
    def _limites_expirados(groups):
        return any(reset_expirado(item.get('reinicia_em'))
                   for group in groups for item in group.get('itens', []))

    def _ler_statusline(self):
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
            updated = datetime.fromisoformat(data['atualizado_em'].replace('Z', '+00:00'))
            if updated.tzinfo is None:
                updated = updated.replace(tzinfo=timezone.utc)
            if (datetime.now(timezone.utc) - updated).total_seconds() > 900:
                return {'_estado': 'velho'}
            limits = data.get('limites')
            if not isinstance(limits, list) or not limits:
                return {'_estado': 'sem_dados'}
            items = [
                {'nome': item.get('nome'), 'pct': item.get('pct'), 'reinicia_em': item.get('reinicia_em')}
                for item in limits
                if isinstance(item, dict) and isinstance(item.get('pct'), (int, float))
            ]
            if not items:
                return {'_estado': 'sem_dados'}
            groups = [{'titulo': 'Limites do plano', 'itens': items}]
            state = 'velho' if self._limites_expirados(groups) else 'ok'
            return {'_estado': state, 'plano': None, 'grupos': groups} if state == 'velho' else {'plano': None, 'grupos': groups}
        except FileNotFoundError:
            return None
        except (OSError, ValueError, TypeError, KeyError):
            return {'_estado': 'sem_dados'}

    def _current(self):
        result = self.consultar()
        if result:
            return {**result, '_estado': 'velho'} if self._limites_expirados(result.get('grupos', [])) else result
        return self._ler_statusline()

    def coletar(self):
        result = self._current()
        if result is None:
            return {'estado': 'sem_dados', 'valor': {'provedores': []}}
        state = result.get('_estado', 'ok')
        groups = result.get('grupos', [])
        session = next((item for group in groups for item in group['itens'] if item['nome'] == 'Sess\u00e3o'), None)
        pct = session.get('pct') if session else None
        if state == 'velho':
            pct = None
        provider = {
            'id': 'claude', 'nome': 'Claude Code', 'plano': result.get('plano'),
            'rotulo': 'Sess\u00e3o', 'pct': pct,
            'reinicia_em': session.get('reinicia_em') if session else None,
            'estado': state,
        }
        return {'estado': state, 'valor': {'provedores': [provider]}}

    def detalhe(self, id='claude'):
        result = self._current()
        if result is None:
            return {'id': id, 'nome': 'Claude Code', 'plano': None, 'estado': 'sem_dados', 'grupos': []}
        state = result.get('_estado', 'ok')
        groups = result.get('grupos', [])
        if state == 'velho':
            groups = [{**group, 'itens': [{**item, 'pct': None} for item in group['itens']]} for group in groups]
        return {'id': id, 'nome': 'Claude Code', 'plano': result.get('plano'), 'estado': state, 'grupos': groups}
