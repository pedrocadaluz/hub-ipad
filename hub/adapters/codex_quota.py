from datetime import datetime, timezone
import json
from pathlib import Path
import queue
import shutil
import subprocess
import threading
import time

from .command_quota import ComandoQuotaAdapter, CommandFailure, reset_expirado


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
    limits = {key: row for key, row in (('sessao', primary), ('semanal', secondary)) if isinstance(row, dict)}
    return {'limites': limits, 'limit_id': result.get('limitId'), 'limit_name': result.get('limitName'), 'plan_type': result.get('planType')}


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
    return {'plano': plan.capitalize() if isinstance(plan, str) and plan else None,
            'limite_id': main.get('limit_id'), 'limite_nome': main.get('limit_name'),
            'limites': main['limites'], 'extras': extras}


def executar_codex_app_server(popen_factory=None, timeout_s=60, monotonic=None, executable_lookup=None):
    """Executa o handshake JSON-RPC sequencial e encerra no retorno do id 2."""
    popen_factory = popen_factory or subprocess.Popen
    monotonic = monotonic or time.monotonic
    executable_lookup = executable_lookup or shutil.which
    try:
        executable = executable_lookup('codex')
        if executable is None: raise FileNotFoundError
    except Exception as error:
        raise CommandFailure('resolver_executavel', type(error).__name__) from None

    try:
        process = popen_factory([executable, 'app-server', '--stdio'], stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                encoding='utf-8', errors='replace', shell=False, bufsize=1)
    except Exception as error:
        raise CommandFailure('iniciar_processo', type(error).__name__) from None

    incoming = queue.Queue()
    def read_output():
        try:
            for line in process.stdout:
                incoming.put(line)
        except Exception as error:
            incoming.put(error)
        finally:
            incoming.put(None)
    reader = threading.Thread(target=read_output, name='hub-codex-stdout', daemon=True)
    reader.start()
    deadline = monotonic() + timeout_s
    stage = 'initialize'

    def send(message):
        process.stdin.write(json.dumps(message, separators=(',', ':')) + '\n')
        process.stdin.flush()

    def wait_response(request_id):
        while True:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise TimeoutError
            try: line = incoming.get(timeout=remaining)
            except queue.Empty: raise TimeoutError from None
            if line is None: raise EOFError
            if isinstance(line, Exception): raise line
            try: message = json.loads(line)
            except (TypeError, ValueError): continue
            if not isinstance(message, dict) or message.get('id') != request_id:
                continue
            if isinstance(message.get('error'), dict):
                raise CommandFailure(stage, classe_excecao='ErroProtocoloCodex')
            if 'result' not in message:
                raise CommandFailure(stage, classe_excecao='RespostaProtocoloInvalida')
            return message

    try:
        send({'id': 1, 'method': 'initialize', 'params': {'clientInfo': {'name': 'hub-ipad', 'title': 'Hub iPad', 'version': '1'}}})
        wait_response(1)
        stage = 'initialized'
        send({'method': 'initialized'})
        stage = 'account/rateLimits/read'
        send({'id': 2, 'method': 'account/rateLimits/read', 'params': {'excludeResetCreditDetails': True}})
        response = wait_response(2)
        return json.dumps(response, separators=(',', ':'))
    except CommandFailure:
        raise
    except Exception as error:
        raise CommandFailure(stage, type(error).__name__) from None
    finally:
        try:
            if process.poll() is None: process.kill()
        except OSError:
            pass
        try: process.wait(timeout=1)
        except (OSError, subprocess.SubprocessError): pass
        reader.join(timeout=1)


class CodexQuotaAdapter(ComandoQuotaAdapter):
    def __init__(self, root=None, initial_delay_s=15):
        super().__init__('codex_quota', 300, 60, ['codex', 'app-server', '--stdio'], analisar_codex, initial_delay_s)
        self.root = Path(root) if root else Path.home() / '.codex' / 'sessions'
        self._offsets = {}
        self._latest = None
        self._updated = None
        self._source_mtime = None

    def _obter_resposta(self):
        return executar_codex_app_server(timeout_s=self.timeout_s)

    def _fallback_logs(self):
        if not self.root.exists(): return None
        for path in self.root.rglob('*.jsonl'):
            try:
                source_mtime = path.stat().st_mtime
                with path.open('rb') as stream:
                    stream.seek(self._offsets.get(path, 0))
                    while raw := stream.readline():
                        found = extrair_limites(raw.decode('utf-8', errors='replace'))
                        if found and (self._source_mtime is None or source_mtime >= self._source_mtime):
                            self._latest = found
                            self._source_mtime = source_mtime
                            self._updated = datetime.fromtimestamp(source_mtime, timezone.utc)
                    self._offsets[path] = stream.tell()
            except OSError: continue
        if not self._latest: return None
        limits = {key: value for key, value in self._latest.items()
                  if key in ('sessao', 'semanal') and isinstance(value, dict)}
        stale_file = self._source_mtime is None or time.time() - self._source_mtime > 900
        stale_reset = any(reset_expirado(row.get('reinicia_em')) for row in limits.values() if isinstance(row, dict))
        if stale_file or stale_reset:
            return {'_estado': 'velho', 'plano': self._latest.get('plano'), 'limites': limits, 'extras': []}
        return {'plano': self._latest.get('plano'), 'limites': limits, 'extras': []}

    def _current(self):
        result = self.consultar()
        if result:
            limits = result.get('limites') or {}
            if isinstance(limits, dict) and any(reset_expirado(row.get('reinicia_em')) for row in limits.values() if isinstance(row, dict)):
                return {**result, '_estado': 'velho'}
            return result
        return self._fallback_logs()

    @staticmethod
    def _detail(id, result, estado='ok'):
        groups = []
        limits = result.get('limites', {}) if result else {}
        if not isinstance(limits, dict): limits = {}
        items = []
        if isinstance(limits.get('sessao'), dict):
            item = {'nome': 'Sessão', **limits['sessao']}
            if estado == 'velho': item['pct'] = None
            items.append(item)
        if isinstance(limits.get('semanal'), dict):
            item = {'nome': 'Semanal', **limits['semanal']}
            if estado == 'velho': item['pct'] = None
            items.append(item)
        groups.append({'titulo': 'Limites do plano', 'itens': items})
        for extra in (result or {}).get('extras', []):
            if not isinstance(extra, dict): continue
            extra_limits = extra.get('limites', {})
            if not isinstance(extra_limits, dict): extra_limits = {}
            extra_items = []
            if isinstance(extra_limits.get('sessao'), dict): extra_items.append({'nome': 'Sessão', **extra_limits['sessao']})
            if isinstance(extra_limits.get('semanal'), dict): extra_items.append({'nome': 'Semanal', **extra_limits['semanal']})
            for item in extra_items:
                if estado == 'velho' or reset_expirado(item.get('reinicia_em')):
                    item['pct'] = None
            groups.append({'titulo': extra.get('limit_name') or extra.get('limit_id') or 'Codex', 'itens': extra_items})
        return {'id': id, 'nome': 'Codex', 'plano': (result or {}).get('plano'), 'estado': estado, 'grupos': groups}

    def coletar(self):
        result = self._current()
        if result is None:
            return {'estado': 'sem_dados', 'valor': {'provedores': []}}
        state = result.get('_estado', 'ok')
        limits = result.get('limites') or {}
        session = limits.get('sessao') if isinstance(limits, dict) else None
        if not isinstance(session, dict): session = None
        pct = session.get('pct') if session else None
        if state == 'velho': pct = None
        provider = {'id': 'codex', 'nome': 'Codex', 'plano': result.get('plano'), 'rotulo': 'Sessão', 'pct': pct, 'reinicia_em': session.get('reinicia_em') if session else None, 'estado': state}
        return {'estado': state, 'valor': {'provedores': [provider]}}

    def detalhe(self, id='codex'):
        result = self._current()
        state = result.get('_estado', 'ok') if result else 'sem_dados'
        return self._detail(id, result, state)


def extrair_limites(line):
    try: data = json.loads(line)
    except (TypeError, json.JSONDecodeError): return None
    if not isinstance(data, dict): return None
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
