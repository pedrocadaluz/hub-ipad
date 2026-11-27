from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
import hmac
import ipaddress
import json
from pathlib import Path
import secrets
import socket
import threading
import time
from urllib.parse import parse_qs, urlparse, urlsplit

from . import demo as demo_data


_IDS = {'cpu', 'memoria', 'internet', 'disco_bateria', 'cotas', 'foco', 'servicos'}
_CONTENT_TYPES = {
    '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8',
    '.js': 'text/javascript; charset=utf-8', '.json': 'application/json; charset=utf-8',
    '.woff': 'font/woff', '.woff2': 'font/woff2', '.svg': 'image/svg+xml',
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.ico': 'image/vnd.microsoft.icon', '.webp': 'image/webp',
}


def tipo_conteudo(suffix):
    return _CONTENT_TYPES.get(suffix, 'application/octet-stream')


def ip_privado(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address.split('%')[0])
        if isinstance(ip, ipaddress.IPv6Address):
            ip = ip.ipv4_mapped or ip
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return False


def criar(config, store, demo=False, collector=None, qr_token_store=None, session_ttl_s=30 * 24 * 60 * 60, max_sessions=50, local_ip=None):
    data_dir = Path(config.data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    sessions = {}
    qr_token = {'value': config.token}
    privacy = {'logs': False}
    demo_github_selection = None
    local_hosts = {'localhost', '127.0.0.1', '::1', socket.gethostname().lower()}
    if local_ip:
        local_hosts.add(str(local_ip).strip('[]').lower())
    if config.host not in ('0.0.0.0', '::', ''):
        local_hosts.add(config.host.strip('[]').lower())
    try:
        local_hosts.update(item[4][0].split('%')[0].lower() for item in socket.getaddrinfo(socket.gethostname(), None))
    except OSError:
        pass
    session_clock = time.monotonic

    def limpar_sessoes_expiradas():
        agora = session_clock()
        for token, expira in list(sessions.items()):
            if expira <= agora:
                sessions.pop(token, None)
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
            response_headers = {'Content-Type': content_type, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'}
            if headers:
                response_headers.update(headers)
            self.send_header('Content-Length', str(len(body)))
            for key, value in response_headers.items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(body)

        def _body(self):
            self._body_error = None
            raw_length = self.headers.get('Content-Length', '0')
            try:
                size = int(raw_length)
            except (TypeError, ValueError):
                self._body_error = HTTPStatus.BAD_REQUEST
                return None
            if size < 0:
                self._body_error = HTTPStatus.BAD_REQUEST
                return None
            if size > 65536:
                self._body_error = HTTPStatus.REQUEST_ENTITY_TOO_LARGE
                return None
            raw = self.rfile.read(size) if size else b''
            if len(raw) != size:
                self._body_error = HTTPStatus.BAD_REQUEST
                return None
            try:
                return json.loads(raw) if raw else None
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._body_error = HTTPStatus.BAD_REQUEST
                return None

        def _host_valido(self):
            value = self.headers.get('Host')
            try:
                parsed = urlsplit('//' + value)
                hostname = (parsed.hostname or '').lower().rstrip('.')
                port = parsed.port
            except (TypeError, ValueError):
                parsed, hostname, port = None, '', None
            if (not hostname or hostname not in local_hosts or parsed.username is not None
                    or parsed.password is not None or parsed.path or parsed.query or parsed.fragment
                    or (port is not None and port != self.server.server_port)):
                self._send(HTTPStatus.FORBIDDEN, {'erro': 'Host not allowed.'})
                return False
            return True

        def _origem_valida(self):
            origin = self.headers.get('Origin')
            host = self.headers.get('Host', '')
            if origin:
                try:
                    parsed_origin = urlsplit(origin)
                    parsed_host = urlsplit('//' + host)
                    if (parsed_origin.scheme.lower() != 'http' or parsed_origin.netloc.lower() != parsed_host.netloc.lower()
                            or parsed_origin.username is not None or parsed_origin.password is not None
                            or parsed_origin.path not in ('', '/') or parsed_origin.query or parsed_origin.fragment):
                        raise ValueError
                except ValueError:
                    self._send(HTTPStatus.FORBIDDEN, {'erro': 'Origin not allowed.'})
                    return False
            fetch_site = self.headers.get('Sec-Fetch-Site')
            if fetch_site and fetch_site.lower() not in ('same-origin', 'none'):
                self._send(HTTPStatus.FORBIDDEN, {'erro': 'Origin not allowed.'})
                return False
            return True

        def _autorizado(self):
            if not ip_privado(self.client_address[0]):
                self._send(HTTPStatus.FORBIDDEN, {'erro': 'Acesso permitido somente na rede local.'})
                return False
            cookie = SimpleCookie(self.headers.get('Cookie', ''))
            morsel = cookie.get('hub_sessao')
            limpar_sessoes_expiradas()
            if morsel is None or morsel.value not in sessions:
                self._send(HTTPStatus.UNAUTHORIZED, {'erro': 'Escaneie o QR code no PC.'})
                return False
            self.server.last_client_activity = __import__('time').monotonic()
            if self.server.collector:
                self.server.collector.definir_cliente_conectado(True)
            return True

        def do_GET(self):
            nonlocal layout
            if not self._host_valido():
                return
            parsed = urlparse(self.path)
            if not ip_privado(self.client_address[0]):
                self._send(HTTPStatus.FORBIDDEN, {'erro': 'Acesso permitido somente na rede local.'})
                return
            query = parse_qs(parsed.query)
            if parsed.path == '/' and 't' in query:
                if not query['t'] or not hmac.compare_digest(query['t'][0], qr_token['value']):
                    self._send(HTTPStatus.UNAUTHORIZED, {'erro': 'QR code inválido. Gere um novo QR no computador.'})
                    return
                limpar_sessoes_expiradas()
                while len(sessions) >= max_sessions:
                    sessions.pop(next(iter(sessions)))
                session = secrets.token_urlsafe(32)
                sessions[session] = session_clock() + session_ttl_s
                cookie = f'hub_sessao={session}; Max-Age=2592000; HttpOnly; SameSite=Lax; Path=/'
                self._static('/', {'Set-Cookie': cookie, 'Cache-Control': 'no-store'})
                return
            if parsed.path == '/' and not query:
                if not self._autorizado():
                    return
                self._static('/')
                return
            if not self._autorizado():
                return
            if parsed.path == '/api/estado' and self.command == 'GET':
                data = demo_data.demo_estado() if demo else self._estado_atual()
                self._send(200, data)
            elif parsed.path == '/api/github/repositorios' and self.command == 'GET':
                adapter = self._github_adapter()
                if demo:
                    self._send(200, demo_data.demo_github_lista(demo_github_selection))
                elif not adapter:
                    self._send(503, {'erro': 'Integração GitHub indisponível.'})
                else:
                    try:
                        self._send(200, adapter.lista_repositorios())
                    except (PermissionError, RuntimeError) as error:
                        self._send(502, adapter._error(error))
            elif parsed.path.startswith('/api/detalhe/cota/'):
                key = parsed.path.rsplit('/', 1)[-1]
                if key not in ('claude', 'codex', 'antigravity', 'outras'):
                    self._send(404, {'erro': 'Detalhe não encontrado.'})
                else:
                    self._send(200, demo_data.demo_detalhe_cota(key) if demo else self._detalhe_cota(key))
            elif parsed.path.startswith('/api/detalhe/servico/'):
                key = parsed.path.rsplit('/', 1)[-1]
                if key not in ('github', 'render', 'vercel', 'supabase'):
                    self._send(404, {'erro': 'Detalhe não encontrado.'})
                else:
                    project_ref = query.get('projeto', [None])[0] if key == 'supabase' else None
                    if key == 'supabase':
                        supabase = self._supabase_adapter()
                        available_refs = demo_data.SUPABASE_PROJECTS if demo else (supabase.project_refs if supabase else [])
                        if project_ref and project_ref not in available_refs:
                            self._send(404, {'erro': 'Projeto Supabase não encontrado.'})
                            return
                    value = demo_data.demo_detalhe_servico(key, project_ref, demo_github_selection) if demo else self._detalhe_servico(key, privacy['logs'], project_ref)
                    if key in ('render', 'vercel') and not privacy['logs']:
                        if 'logs' in value: value['logs'] = None
                        if 'log_build' in value: value['log_build'] = None
                        value['logs_privados'] = True
                    elif key in ('render', 'vercel') and 'logs_privados' in value:
                        value['logs_privados'] = False
                    self._send(200, value)
            elif parsed.path == '/api/layout':
                self._send(200, layout)
            elif parsed.path == '/api/privacidade':
                self._send(200, privacy)
            else:
                self._static(parsed.path)

        def _block(self, key, default_value=None):
            block = store.snapshot().get(key)
            if block is None:
                return {'estado': 'sem_dados', 'atualizado_em': None, 'valor': default_value if default_value is not None else {}}
            return block

        def _estado_atual(self):
            from datetime import datetime, timezone
            pc = self._block('pc')
            providers = []
            provider_map = [('claude_quota', 'claude', 'Claude Code', 'Sess\u00e3o'), ('codex_quota', 'codex', 'Codex', 'Sess\u00e3o'), ('agy_quota', 'antigravity', 'Antigravity', 'Sess\u00e3o \u00b7 Gemini')]
            for key, pid, name, label in provider_map:
                block = self._block(key)
                value = block['valor']
                found = value.get('provedores', []) if isinstance(value, dict) else []
                match = next((item for item in found if item.get('id') == pid), None)
                if match:
                    providers.append(match)
                else:
                    providers.append({'id': pid, 'nome': name, 'plano': None, 'rotulo': label, 'pct': None, 'estado': block['estado']})
            quota_states = [p['estado'] for p in providers]
            cotas_state = 'ok' if 'ok' in quota_states else ('velho' if 'velho' in quota_states else 'sem_dados')
            cotas = {'estado': cotas_state, 'atualizado_em': None, 'valor': {'provedores': providers, 'outras': {'rotulo': 'GPT, Gemini, Fable e outras', 'total': sum(max(0, len(item.get('grupos', [])) - 1) for item in (self._detalhe_cota('claude'), self._detalhe_cota('codex'), self._detalhe_cota('antigravity')))}}}
            foco = self._block('foco', {'titulo': '', 'semana': '', 'secoes': []})
            services = []
            for sid, name in [('github', 'GitHub'), ('render', 'Render'), ('vercel', 'Vercel'), ('supabase', 'Supabase')]:
                block = self._block(sid)
                value = block['valor']
                services.append({'id': sid, 'nome': name, 'status': value.get('status', block['estado']) if isinstance(value, dict) else block['estado'], 'resumo': value.get('resumo', 'SEM DADOS') if isinstance(value, dict) else 'SEM DADOS'})
            states = [item['status'] for item in services]
            return {'gerado_em': datetime.now(timezone.utc).isoformat(), 'pc': pc, 'cotas': cotas, 'foco': foco, 'servicos': {'estado': 'ok' if 'ok' in states else 'sem_dados', 'atualizado_em': None, 'valor': services}}

        def _detalhe_cota(self, key):
            adapter_id = {'claude':'claude_quota', 'codex':'codex_quota', 'antigravity':'agy_quota'}.get(key)
            adapter = next((a for a in collector.adapters if a.id == adapter_id), None) if collector else None
            if key == 'outras':
                groups = []
                for quota_id, provider_name in [('claude', 'Claude Code'), ('codex', 'Codex'), ('antigravity', 'Antigravity')]:
                    detail = self._detalhe_cota(quota_id)
                    for group in detail.get('grupos', [])[1:]:
                        groups.append({'titulo': f"{provider_name} \u00b7 {group['titulo']}", 'itens': group.get('itens', [])})
                return {'id': 'outras', 'nome': 'Outras cotas', 'estado': 'ok' if groups else 'sem_dados', 'grupos': groups}
            if adapter and hasattr(adapter, 'detalhe'):
                try: return adapter.detalhe(key)
                except Exception: pass
            return {'id': key, 'nome': key, 'plano': None, 'estado': 'sem_dados', 'grupos': []}

        def _github_adapter(self):
            return next((a for a in collector.adapters if a.id == 'github'), None) if collector else None

        def _supabase_adapter(self):
            return next((a for a in collector.adapters if a.id == 'supabase'), None) if collector else None

        def _detalhe_servico(self, key, reveal_logs, project_ref=None):
            adapter = next((a for a in collector.adapters if a.id == key), None) if collector else None
            if adapter and hasattr(adapter, 'detalhe'):
                try:
                    value = adapter.detalhe(project_ref or key, revelado=reveal_logs)
                    if not reveal_logs and isinstance(value, dict):
                        if 'logs' in value: value['logs'] = None
                        if 'log_build' in value: value['log_build'] = None
                        if 'logs_privados' in value: value['logs_privados'] = True
                    return value
                except Exception: return {'estado': 'erro', 'mensagem': 'Falha ao consultar o serviço.'}
            return {}

        def _static(self, url_path, headers=None):
            root = Path(__file__).resolve().parent.parent / 'web'
            root = root.absolute()
            name = 'index.html' if url_path == '/' else url_path.lstrip('/')
            unresolved = root / name
            target = unresolved.resolve()
            if root.is_symlink() or target == root.resolve() or root.resolve() not in target.parents:
                self._send(403, {'erro': 'Caminho inválido.'}); return
            current = root
            for part in Path(name).parts:
                current = current / part
                if current.is_symlink():
                    self._send(403, {'erro': 'Symlink forbidden.'}); return
            try:
                if not target.is_file():
                    self._send(404, {'erro': 'Not a file.'}); return
                content = target.read_bytes()
            except OSError:
                self._send(404, {'erro': 'Página não encontrada.'}); return
            response_headers = {'Cache-Control': 'public, max-age=300'}
            if headers:
                response_headers.update(headers)
            self._send(200, content, tipo_conteudo(target.suffix), response_headers)

        def do_PUT(self):
            nonlocal layout, demo_github_selection
            if not self._host_valido() or not self._origem_valida():
                return
            parsed = urlparse(self.path)
            if not self._autorizado(): return
            value = self._body()
            if self._body_error:
                self._send(self._body_error, {'erro': 'Request body invalid.'})
                return
            if parsed.path == '/api/github/selecao':
                if demo:
                    nomes = value.get('repos') if isinstance(value, dict) else None
                    disponiveis = {repo['nome'] for repo in demo_data.demo_github_catalogo()}
                    if not isinstance(nomes, list) or len(nomes) > 30 or any(not isinstance(nome, str) or nome not in disponiveis for nome in nomes) or len(set(nomes)) != len(nomes):
                        self._send(400, {'erro': 'Seleção inválida.'}); return
                    demo_github_selection = list(nomes)
                    self._send(200, {'repos': demo_github_selection})
                    return
                adapter = self._github_adapter()
                if not adapter:
                    self._send(503, {'erro': 'Integração GitHub indisponível.'}); return
                if not isinstance(value, dict) or not isinstance(value.get('repos'), list):
                    self._send(400, {'erro': 'Seleção inválida.'}); return
                try:
                    repos = adapter.salvar_selecao(value['repos'])
                except ValueError:
                    self._send(400, {'erro': 'Seleção inválida.'}); return
                except (PermissionError, RuntimeError) as error:
                    self._send(502, adapter._error(error)); return
                self._send(200, {'repos': repos})
            elif parsed.path == '/api/layout':
                blocos = value.get('blocos') if isinstance(value, dict) else None
                validos = isinstance(blocos, list) and all(
                    isinstance(item, dict) and item.get('id') in _IDS
                    and isinstance(item.get('visivel'), bool)
                    and isinstance(item.get('ordem'), int) and not isinstance(item.get('ordem'), bool)
                    for item in blocos
                )
                if not isinstance(value, dict) or value.get('versao') != 1 or not validos:
                    self._send(400, {'erro': 'Layout inválido.'}); return
                layout = {'versao': 1, 'blocos': [{key: item[key] for key in ('id', 'visivel', 'ordem')} for item in blocos]}
                layout_file.write_text(json.dumps(layout, ensure_ascii=False), encoding='utf-8')
                self._send(200, layout)
            elif parsed.path == '/api/privacidade' and isinstance(value, dict):
                privacy['logs'] = bool(value.get('logs', False))
                self._send(200, privacy)
            else:
                self._send(404, {'erro': 'Rota não encontrada.'})

    class Server(ThreadingHTTPServer):
        daemon_threads = True
        allow_reuse_address = True
        max_concurrent_connections = 32

        def __init__(self, *args, **kwargs):
            self._connection_slots = threading.BoundedSemaphore(self.max_concurrent_connections)
            super().__init__(*args, **kwargs)

        def process_request(self, request, client_address):
            if not self._connection_slots.acquire(blocking=False):
                try:
                    request.sendall(b'HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 0\r\n\r\n')
                except OSError:
                    pass
                self.shutdown_request(request)
                return
            try:
                super().process_request(request, client_address)
            except BaseException:
                self._connection_slots.release()
                raise

        def process_request_thread(self, request, client_address):
            try:
                super().process_request_thread(request, client_address)
            finally:
                self._connection_slots.release()

        def get_request(self):
            request, address = super().get_request()
            request.settimeout(10)
            if not ip_privado(address[0]):
                request.close()
                raise OSError('conexão fora da rede privada recusada')
            return request, address

    server = Server((config.host, config.port), Handler)
    server.session_count = lambda: (limpar_sessoes_expiradas() or len(sessions))
    server.collector = collector
    server.last_client_activity = __import__('time').monotonic()

    def gerar_novo_qr():
        novo = qr_token_store.gerar_novo() if qr_token_store else secrets.token_urlsafe(32)
        qr_token['value'] = novo
        sessions.clear()
        return novo

    server.qr_token = lambda: qr_token['value']
    server.gerar_novo_qr = gerar_novo_qr
    return server

