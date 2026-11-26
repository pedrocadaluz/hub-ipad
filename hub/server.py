from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
import hmac
import ipaddress
import json
from pathlib import Path
import secrets
from urllib.parse import parse_qs, urlparse

from . import demo as demo_data


_IDS = {'cpu', 'memoria', 'internet', 'disco_bateria', 'cotas', 'foco', 'servicos'}


def ip_privado(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address.split('%')[0])
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return False


def criar(config, store, demo=False):
    data_dir = Path(config.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    sessions = set()
    privacy = {'foco': False, 'logs': False}
    layout_file = data_dir / 'layout.json'
    default_layout = {'versao': 1, 'blocos': [{'id': name, 'visivel': True, 'ordem': i + 1} for i, name in enumerate(['cpu', 'memoria', 'internet', 'disco_bateria', 'cotas', 'foco', 'servicos'])]}
    try:
        layout = json.loads(layout_file.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        layout = default_layout

    class Handler(BaseHTTPRequestHandler):
        server_version = 'HubIpad/1.0'

        def log_message(self, fmt, *args):
            return

        def _send(self, status, payload, content_type='application/json; charset=utf-8', headers=None):
            body = payload if isinstance(payload, bytes) else (payload.encode('utf-8') if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False).encode('utf-8'))
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            if headers:
                for key, value in headers.items():
                    self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            try:
                size = min(int(self.headers.get('Content-Length', '0')), 65536)
                return json.loads(self.rfile.read(size)) if size else None
            except (ValueError, json.JSONDecodeError):
                return None

        def _autorizado(self):
            if not ip_privado(self.client_address[0]):
                self._send(HTTPStatus.FORBIDDEN, {'erro': 'Acesso permitido somente na rede local.'})
                return False
            cookie = SimpleCookie(self.headers.get('Cookie', ''))
            morsel = cookie.get('hub_sessao')
            if morsel is None or morsel.value not in sessions:
                self._send(HTTPStatus.UNAUTHORIZED, {'erro': 'Escaneie o QR code no PC.'})
                return False
            self.server.last_client_activity = __import__('time').monotonic()
            return True

        def do_GET(self):
            nonlocal layout
            parsed = urlparse(self.path)
            if not ip_privado(self.client_address[0]):
                self._send(HTTPStatus.FORBIDDEN, {'erro': 'Acesso permitido somente na rede local.'})
                return
            query = parse_qs(parsed.query)
            if parsed.path == '/' and query.get('t') and hmac.compare_digest(query['t'][0], config.token):
                session = secrets.token_urlsafe(32)
                sessions.add(session)
                cookie = f'hub_sessao={session}; HttpOnly; SameSite=Lax; Path=/'
                self._send(HTTPStatus.OK, '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Hub iPad</title><p>Conectado. Abra o painel.</p></html>', 'text/html; charset=utf-8', {'Set-Cookie': cookie})
                return
            if parsed.path == '/' and not query:
                self._send(HTTPStatus.UNAUTHORIZED, '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Hub iPad</title><p>Escaneie o QR code no PC.</p></html>', 'text/html; charset=utf-8')
                return
            if not self._autorizado():
                return
            if parsed.path == '/api/estado' and self.command == 'GET':
                data = demo_data.demo_estado() if demo else {'gerado_em': __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(), **store.snapshot()}
                if not demo:
                    data = self._normalizar_estado(data)
                self._send(200, data)
            elif parsed.path.startswith('/api/detalhe/cota/'):
                key = parsed.path.rsplit('/', 1)[-1]
                if key not in ('claude', 'codex', 'antigravity', 'outras'):
                    self._send(404, {'erro': 'Detalhe não encontrado.'})
                else:
                    self._send(200, demo_data.demo_detalhe_cota(key) if demo else {'id': key, 'nome': key, 'plano': None, 'grupos': []})
            elif parsed.path.startswith('/api/detalhe/servico/'):
                key = parsed.path.rsplit('/', 1)[-1]
                if key not in ('github', 'render', 'vercel', 'supabase'):
                    self._send(404, {'erro': 'Detalhe não encontrado.'})
                else:
                    value = demo_data.demo_detalhe_servico(key) if demo else {}
                    if key in ('render', 'vercel') and not privacy['logs']:
                        if 'logs' in value: value['logs'] = None
                        if 'log_build' in value: value['log_build'] = None
                        value['logs_privados'] = True
                    self._send(200, value)
            elif parsed.path == '/api/layout':
                self._send(200, layout)
            elif parsed.path == '/api/privacidade':
                self._send(200, privacy)
            else:
                self._static(parsed.path)

        @staticmethod
        def _normalizar_estado(data):
            if not all(key in data for key in ('pc', 'cotas', 'foco', 'servicos')):
                return {**demo_data.demo_estado(), **data}
            return data

        def _static(self, url_path):
            root = Path(__file__).resolve().parent.parent / 'web'
            name = 'index.html' if url_path == '/' else url_path.lstrip('/')
            target = (root / name).resolve()
            if root.resolve() not in target.parents and target != root.resolve():
                self._send(403, {'erro': 'Caminho inválido.'}); return
            try:
                content = target.read_bytes()
            except OSError:
                self._send(404, {'erro': 'Página não encontrada.'}); return
            types = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8', '.woff2': 'font/woff2'}
            self._send(200, content, types.get(target.suffix, 'application/octet-stream'))

        def do_PUT(self):
            nonlocal layout
            parsed = urlparse(self.path)
            if not self._autorizado(): return
            value = self._body()
            if parsed.path == '/api/layout':
                if not isinstance(value, dict) or value.get('versao') != 1 or not isinstance(value.get('blocos'), list) or any(not isinstance(b, dict) or b.get('id') not in _IDS for b in value['blocos']):
                    self._send(400, {'erro': 'Layout inválido.'}); return
                layout = value
                layout_file.write_text(json.dumps(layout, ensure_ascii=False), encoding='utf-8')
                self._send(200, layout)
            elif parsed.path == '/api/privacidade' and isinstance(value, dict):
                privacy['foco'] = bool(value.get('foco', False))
                privacy['logs'] = bool(value.get('logs', False))
                self._send(200, privacy)
            else:
                self._send(404, {'erro': 'Rota não encontrada.'})

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True

        def get_request(self):
            request, address = super().get_request()
            if not ip_privado(address[0]):
                request.close()
                raise OSError('conexão fora da rede privada recusada')
            return request, address

    server = Server((config.host, config.port), Handler)
    server.session_count = lambda: len(sessions)
    server.last_client_activity = __import__('time').monotonic()
    return server

