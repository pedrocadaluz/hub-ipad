from datetime import datetime, timezone
import json
from pathlib import Path

from .command_quota import ComandoQuotaAdapter


def _janela(row):
    if not isinstance(row, dict): return None
    pct = row.get('usedPercent')
    if not isinstance(pct, (int, float)) or isinstance(pct, bool): return None
    reset = row.get('resetsAt')
    if isinstance(reset, (int, float)):
        try: reset = datetime.fromtimestamp(reset, timezone.utc).isoformat()
        except (OverflowError, OSError, ValueError): reset = None
    return {'pct': max(0, min(100, round(pct))), 'reinicia_em': reset if isinstance(reset, str) else None}


def _limites_api(result):
    if not isinstance(result, dict): return None
    primary = _janela(result.get('primary'))
    secondary = _janela(result.get('secondary'))
    if not primary and not secondary: return None
    return {'sessao': primary, 'semanal': secondary, 'limit_id': result.get('limitId'), 'limit_name': result.get('limitName'), 'plan_type': result.get('planType')}


def analisar_codex(stdout):
    responses = []
    for line in stdout.splitlines():
        try: value = json.loads(line)
        except (ValueError, TypeError): continue
        if isinstance(value, dict) and value.get('id') == 2 and isinstance(value.get('result'), dict):
            responses.append(value['result'])
    if not responses: return None
    result = responses[-1]
    raw_main = result.get('rateLimits')
    main = _limites_api(raw_main)
    if main is None and isinstance(raw_main, list):
        main = next((found for row in raw_main if (found := _limites_api(row))), None)
    extras = []
    by_id = result.get('rateLimitsByLimitId') or {}
    if isinstance(by_id, dict):
        for key, row in by_id.items():
            parsed = _limites_api(row)
            if parsed:
                parsed['limit_id'] = parsed.get('limit_id') or key
                if parsed['limit_id'] != (main or {}).get('limit_id'):
                    extras.append(parsed)
    if main is None:
        main = next(iter(extras), None)
        if main in extras: extras.remove(main)
    if main is None: return None
    plan = main.get('plan_type') or (raw_main.get('planType') if isinstance(raw_main, dict) else None)
    return {'plano': plan.capitalize() if isinstance(plan, str) and plan else None, 'limites': main, 'extras': extras}


def extrair_limites(line):
    try: data = json.loads(line)
    except (TypeError, json.JSONDecodeError): return None
    payload = data.get('payload', data)
    if not isinstance(payload, dict): return None
    info = payload.get('info')
    candidates = [info.get('rate_limits') if isinstance(info, dict) else None, payload.get('rate_limits')]
    for rates in candidates:
        if not isinstance(rates, dict): continue
        output = {}
        for key, label in (('primary', 'sessao'), ('secondary', 'semanal')):
            value = rates.get(key)
            if not isinstance(value, dict): continue
            pct = value.get('used_percent', value.get('used_percentage'))
            reset = value.get('resets_at', value.get('reset_at'))
            if isinstance(pct, (int, float)) and not isinstance(pct, bool):
                if isinstance(reset, (int, float)):
                    try: reset = datetime.fromtimestamp(reset, timezone.utc).isoformat()
                    except (OverflowError, OSError, ValueError): reset = None
                output[label] = {'pct': max(0, min(100, float(pct))), 'reinicia_em': reset if isinstance(reset, str) else None}
        if output: return output
    return None


class CodexQuotaAdapter(ComandoQuotaAdapter):
    def __init__(self, root=None, initial_delay_s=15):
        super().__init__('codex_quota', 300, 60, ['codex', 'app-server', '--stdio'], analisar_codex, initial_delay_s)
        self.root = Path(root) if root else Path.home() / '.codex' / 'sessions'
        self._offsets = {}
        self._latest = None
        self._updated = None

    def stdin(self):
        messages = [
            {'id': 1, 'method': 'initialize', 'params': {'clientInfo': {'name': 'hub-ipad', 'title': 'Hub iPad', 'version': '1'}}},
            {'method': 'initialized'},
            {'id': 2, 'method': 'account/rateLimits/read', 'params': {'excludeResetCreditDetails': True}},
        ]
        return ''.join(json.dumps(item, separators=(',', ':')) + '\n' for item in messages)

    def _fallback_logs(self):
        if not self.root.exists(): return None
        for path in self.root.rglob('*.jsonl'):
            try:
                with path.open('rb') as stream:
                    stream.seek(self._offsets.get(path, 0))
                    while raw := stream.readline():
                        found = extrair_limites(raw.decode('utf-8', errors='replace'))
                        if found:
                            self._latest = found
                            self._updated = datetime.now(timezone.utc)
                    self._offsets[path] = stream.tell()
            except OSError: continue
        if not self._latest: return None
        if (datetime.now(timezone.utc) - self._updated).total_seconds() > 900: return {'_estado': 'velho'}
        limites = self._latest
        return {'plano': None, 'limites': {'sessao': limites.get('sessao'), 'semanal': limites.get('semanal')}, 'extras': []}

    def _current(self): return self.consultar() or self._fallback_logs()

    @staticmethod
    def _detail(id, result, estado='ok'):
        groups = []
        limits = result.get('limites', {}) if result else {}
        items = []
        if limits.get('sessao'): items.append({'nome': 'Sessão', **limits['sessao']})
        if limits.get('semanal'): items.append({'nome': 'Semanal', **limits['semanal']})
        groups.append({'titulo': 'Limites do plano', 'itens': items})
        for extra in (result or {}).get('extras', []):
            extra_items = []
            if extra.get('sessao'): extra_items.append({'nome': 'Sessão', **extra['sessao']})
            if extra.get('semanal'): extra_items.append({'nome': 'Semanal', **extra['semanal']})
            groups.append({'titulo': extra.get('limit_name') or extra.get('limit_id') or 'Codex', 'itens': extra_items})
        return {'id': id, 'nome': 'Codex', 'plano': (result or {}).get('plano'), 'estado': estado, 'grupos': groups}

    def coletar(self):
        result = self._current()
        if result is None or result.get('_estado'):
            state = result.get('_estado', 'sem_dados') if result else 'sem_dados'
            return {'estado': state, 'valor': {'provedores': []}}
        limits = result.get('limites') or {}
        session = limits.get('sessao')
        provider = {'id': 'codex', 'nome': 'Codex', 'plano': result.get('plano'), 'rotulo': 'Sessão', 'pct': session.get('pct') if session else None, 'reinicia_em': session.get('reinicia_em') if session else None, 'estado': 'ok'}
        value = {'provedores': [provider]}
        return {'estado': 'ok', 'valor': value}

    def detalhe(self, id='codex'):
        result = self._current()
        state = result.get('_estado') if result and result.get('_estado') else ('ok' if result else 'sem_dados')
        return self._detail(id, result if result and not result.get('_estado') else None, state)
