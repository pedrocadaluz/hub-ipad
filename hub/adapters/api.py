from email.message import Message
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json
import time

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

    def _get_json(self, url):
        headers = {'Accept': 'application/json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        if url in self._etag:
            headers['If-None-Match'] = self._etag[url]
        for attempt in range(3):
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
            except (URLError, TimeoutError, OSError, json.JSONDecodeError):
                raise RuntimeError('Serviço indisponível no momento.') from None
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

    def _cached_detail(self, key, loader):
        now = time.monotonic()
        entry = self._details.get(key)
        if entry and now - entry[0] < 30:
            return entry[1]
        result = loader()
        self._details[key] = (now, result)
        return result
