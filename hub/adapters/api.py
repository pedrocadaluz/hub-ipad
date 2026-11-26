from email.message import Message
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json
import time
from datetime import datetime, timezone

from .diagnostics import DiagnosticLogger
from .base import Adapter


class ApiAdapter(Adapter):
    base_url = ''

    def __init__(self, id, token=None, intervalo_s=60, timeout_s=8, fetch=None, sleep=time.sleep):
        super().__init__(id, intervalo_s, timeout_s, remoto=True)
        self.token = token
        self.fetch = fetch
        self.sleep = sleep
        self._etag = {}
        self._cache = {}
        self._details = {}
        self._diagnostico = None

    def habilitar_diagnostico(self, path):
        self._diagnostico = DiagnosticLogger(path)

    def _registrar_diagnostico(self, url, status, iniciado):
        if self._diagnostico:
            try:
                self._diagnostico.registrar(self.id, url, status, (time.perf_counter() - iniciado) * 1000)
            except OSError:
                pass

    def _get_json(self, url):
        headers = {'Accept': 'application/json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        if url in self._etag:
            headers['If-None-Match'] = self._etag[url]
        for attempt in range(3):
            iniciado = time.perf_counter()
            try:
                if self.fetch:
                    response = self.fetch(url, headers)
                    status, body = response if isinstance(response, tuple) else (200, response)
                    response_headers = {}
                else:
                    request = Request(url, headers=headers, method='GET')
                    with urlopen(request, timeout=self.timeout_s) as response:
                        status = response.status
                        response_headers = response.headers
                        raw = response.read()
                        content_type = response.headers.get('Content-Type', '')
                    body = (json.loads(raw.decode('utf-8')) if 'json' in content_type.lower() else raw.decode('utf-8', errors='replace')) if raw else None
                self._registrar_diagnostico(url, status, iniciado)
                if status == 304:
                    return self._cache.get(url)
                if status == 429:
                    if attempt < 2:
                        self.sleep((attempt + 1) * 0.25)
                        continue
                    raise RuntimeError('Limite temporário da API.')
                if status in (401, 403):
                    raise PermissionError('Credencial inválida ou sem permissão de leitura.')
                if status < 200 or status >= 300:
                    raise RuntimeError('Falha ao consultar serviço externo.')
                etag = response_headers.get('ETag') if response_headers else None
                if etag:
                    self._etag[url] = etag
                self._cache[url] = body
                return body
            except HTTPError as error:
                self._registrar_diagnostico(url, f'HTTP {error.code}', iniciado)
                if error.code == 304:
                    return self._cache.get(url)
                if error.code == 429 and attempt < 2:
                    retry = error.headers.get('Retry-After', '')
                    try: wait_s = min(5, max(0.1, float(retry)))
                    except ValueError: wait_s = (attempt + 1) * 0.25
                    self.sleep(wait_s)
                    continue
                if error.code in (401, 403):
                    raise PermissionError('Credencial inválida ou sem permissão de leitura.') from None
                raise RuntimeError('Falha ao consultar serviço externo.') from None
            except PermissionError:
                raise
            except (URLError, TimeoutError, OSError, json.JSONDecodeError) as error:
                self._registrar_diagnostico(url, type(error).__name__, iniciado)
                raise RuntimeError('Serviço indisponível no momento.') from None
            except Exception as error:
                self._registrar_diagnostico(url, type(error).__name__, iniciado)
                raise
        raise RuntimeError('Limite temporário da API.')

    def _missing(self):
        return {'estado': 'sem_dados', 'status': 'sem_dados', 'resumo': 'SEM DADOS'}

    def _error(self, error):
        message = 'Acesso negado. Verifique a credencial e as permissões.' if isinstance(error, PermissionError) else str(error)
        return {'estado': 'erro', 'status': 'erro', 'resumo': message[:100]}

    @staticmethod
    def truncar(texto, limite=120):
        value = str(texto or '')
        return value if len(value) <= limite else value[:limite - 3] + '...'

    @staticmethod
    def tempo_relativo(value, agora=None):
        if value is None:
            return None
        try:
            if isinstance(value, (int, float)) or str(value).isdigit():
                timestamp = float(value)
                if timestamp > 10_000_000_000:
                    timestamp /= 1000
                instante = datetime.fromtimestamp(timestamp, timezone.utc)
            else:
                instante = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
                if instante.tzinfo is None:
                    instante = instante.replace(tzinfo=timezone.utc)
                instante = instante.astimezone(timezone.utc)
        except (OverflowError, OSError, TypeError, ValueError):
            return None
        segundos = max(0, int(((agora or datetime.now(timezone.utc)).astimezone(timezone.utc) - instante).total_seconds()))
        if segundos < 60:
            return 'agora'
        if segundos < 3600:
            return f'há {segundos // 60} min'
        if segundos < 86400:
            return f'há {segundos // 3600} h'
        return f'há {segundos // 86400} d'

    def _cached_detail(self, key, loader):
        now = time.monotonic()
        entry = self._details.get(key)
        if entry and now - entry[0] < 30:
            return entry[1]
        result = loader()
        self._details[key] = (now, result)
        return result
