import http.client
import json
import socket
import threading
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

from hub.server import criar
from hub.server import tipo_conteudo
from hub.state import Store


def setup_server(tmp_path):
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    server = criar(config, Store(), demo=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def request(server, path, cookie=None, method='GET', body=None, extra_headers=None):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=4)
    headers = {}
    if cookie:
        headers['Cookie'] = cookie
    if body is not None:
        headers['Content-Type'] = 'application/json'
    if extra_headers:
        headers.update(extra_headers)
    conn.request(method, path, json.dumps(body) if body is not None else None, headers)
    response = conn.getresponse()
    result = response.status, response.getheader('Set-Cookie'), response.read()
    conn.close()
    return result


def test_host_desconhecido_e_bloqueado(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        assert request(server, '/?t=qr-demo-token', extra_headers={'Host': 'evil.example'})[0] == 403
        assert request(server, '/?t=qr-demo-token', extra_headers={'Host': f'localhost:{server.server_port}'})[0] == 200
    finally:
        server.shutdown(); server.server_close()


def test_host_ip_local_anunciado_e_permitido(tmp_path):
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    server = criar(config, Store(), demo=True, local_ip='192.168.1.45')
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        headers = {'Host': f'192.168.1.45:{server.server_port}'}
        assert request(server, '/?t=qr-demo-token', extra_headers=headers)[0] == 200
    finally:
        server.shutdown(); server.server_close()


def test_put_bloqueia_origin_e_sec_fetch_site_cross_site(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        cookie = cookie.split(';')[0]
        assert request(server, '/api/privacidade', cookie, 'PUT', {'logs': True}, {'Origin': 'http://evil.example'})[0] == 403
        assert request(server, '/api/privacidade', cookie, 'PUT', {'logs': True}, {'Origin': f'http://127.0.0.1:{server.server_port}/nao-origem'})[0] == 403
        assert request(server, '/api/privacidade', cookie, 'PUT', {'logs': True}, {'Sec-Fetch-Site': 'cross-site'})[0] == 403
        assert request(server, '/api/privacidade', cookie, 'PUT', {'logs': True}, {'Origin': f'http://127.0.0.1:{server.server_port}', 'Sec-Fetch-Site': 'same-origin'})[0] == 200
    finally:
        server.shutdown(); server.server_close()


def test_ip_mapeado_ipv4_respeita_restricao_privada():
    from hub.server import ip_privado
    assert ip_privado('::ffff:127.0.0.1')
    assert not ip_privado('::ffff:8.8.8.8')


@pytest.mark.parametrize('length', ['-1', 'invalido'])
def test_content_length_invalido_retorna_400(tmp_path, length):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port)
        conn.putrequest('PUT', '/api/privacidade')
        conn.putheader('Cookie', cookie.split(';')[0])
        conn.putheader('Content-Length', length)
        conn.endheaders()
        conn.sock.shutdown(socket.SHUT_WR)
        response = conn.getresponse()
        assert response.status == 400
        response.read(); conn.close()
    finally:
        server.shutdown(); server.server_close()


def test_layout_descarta_chaves_extras_e_valida_tipos(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        cookie = cookie.split(';')[0]
        value = {'versao': 1, 'blocos': [{'id': 'foco', 'visivel': True, 'ordem': 1, 'payload': '<script>'}]}
        assert request(server, '/api/layout', cookie, 'PUT', value)[0] == 200
        assert json.loads(request(server, '/api/layout', cookie)[2])['blocos'] == [{'id': 'foco', 'visivel': True, 'ordem': 1}]
        for invalid in (
            {'versao': 1, 'blocos': [{'id': 'foco', 'visivel': 'sim', 'ordem': 1}]},
            {'versao': 1, 'blocos': [{'id': 'foco', 'visivel': True, 'ordem': True}]},
            {'versao': 1, 'blocos': [{'id': 'desconhecido', 'visivel': True, 'ordem': 1}]},
        ):
            assert request(server, '/api/layout', cookie, 'PUT', invalid)[0] == 400
    finally:
        server.shutdown(); server.server_close()


def test_sessao_tem_limite_de_50(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        cookies = []
        for _ in range(51):
            _, cookie, _ = request(server, '/?t=qr-demo-token')
            cookies.append(cookie.split(';')[0])
        assert server.session_count() == 50
        assert request(server, '/api/estado', cookies[0])[0] == 401
        assert request(server, '/api/estado', cookies[-1])[0] == 200
    finally:
        server.shutdown(); server.server_close()


def test_sessao_expira_apos_ttl(tmp_path):
    from hub.server import criar
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    server = criar(config, Store(), demo=True, session_ttl_s=0.01)
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        import time; time.sleep(0.02)
        assert request(server, '/api/estado', cookie.split(';')[0])[0] == 401
    finally:
        server.shutdown(); server.server_close()


def test_estatico_recusa_symlink_e_diretorio(tmp_path, monkeypatch):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        original = Path.is_symlink
        with monkeypatch.context() as context:
            context.setattr(Path, 'is_symlink', lambda path: path.name == 'github.json' or original(path))
            assert request(server, '/demo/github.json', cookie.split(';')[0])[0] == 403
        assert request(server, '/css/', cookie.split(';')[0])[0] == 404
    finally:
        server.shutdown(); server.server_close()


def test_limite_de_conexoes_concorrentes_devolve_503(tmp_path):
    server, _ = setup_server(tmp_path)
    sockets = []
    try:
        for _ in range(server.max_concurrent_connections):
            conn = socket.create_connection(('127.0.0.1', server.server_port), timeout=2)
            conn.sendall(f'GET / HTTP/1.1\r\nHost: localhost:{server.server_port}\r\n'.encode())
            sockets.append(conn)
        import time
        deadline = time.monotonic() + 2
        while server._connection_slots._value and time.monotonic() < deadline:
            time.sleep(0.01)
        assert server._connection_slots._value == 0
        excess = socket.create_connection(('127.0.0.1', server.server_port), timeout=2)
        assert excess.recv(128).startswith(b'HTTP/1.1 503')
        excess.close()
    finally:
        for conn in sockets:
            conn.close()
        server.shutdown(); server.server_close()


def test_sem_sessao_401(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        assert request(server, '/api/estado')[0] == 401
    finally:
        server.shutdown()
        server.server_close()


def test_svg_tem_mime_type_de_imagem():
    assert tipo_conteudo('.svg') == 'image/svg+xml'


@pytest.mark.parametrize(('extensao', 'esperado'), [
    ('.png', 'image/png'), ('.jpg', 'image/jpeg'), ('.woff2', 'font/woff2'),
    ('.woff', 'font/woff'), ('.ico', 'image/vnd.microsoft.icon'),
    ('.json', 'application/json; charset=utf-8'), ('.webp', 'image/webp'),
])
def test_tipo_conteudo_por_extensao(extensao, esperado):
    assert tipo_conteudo(extensao) == esperado


def test_estaticos_enviam_nosniff_e_cache_curto(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port)
        conn.request('GET', '/demo/github.json', headers={'Cookie': cookie.split(';')[0]})
        response = conn.getresponse(); response.read()
        assert response.getheader('X-Content-Type-Options') == 'nosniff'
        assert response.getheader('Cache-Control') == 'public, max-age=300'
        assert response.getheader('Content-Type') == 'application/json; charset=utf-8'
        conn.close()
    finally:
        server.shutdown(); server.server_close()


def test_demo_lista_repositorios(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        status, _, body = request(server, '/api/github/repositorios', cookie.split(';')[0])
        result = json.loads(body)
        assert status == 200
        assert result['total'] == 12 and result['limite_selecao'] == 30
        assert len(result['repos']) == 12
        assert sum(repo['selecionado'] for repo in result['repos']) == 5
        assert any(repo['privado'] for repo in result['repos'])
        assert len({repo['ultimo_push_em'] for repo in result['repos']}) > 1
        pushes = [datetime.fromisoformat(repo['ultimo_push_em']) for repo in result['repos']]
        assert pushes == sorted(pushes, reverse=True)
    finally:
        server.shutdown(); server.server_close()


def test_demo_selecao_persiste(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        session = cookie.split(';')[0]
        _, _, initial = request(server, '/api/github/repositorios', session)
        names = [repo['nome'] for repo in json.loads(initial)['repos']]
        chosen = names[5:7]
        status, _, body = request(server, '/api/github/selecao', session, 'PUT', {'repos': chosen})
        assert status == 200 and json.loads(body) == {'repos': chosen}
        _, _, selected = request(server, '/api/github/repositorios', session)
        result = json.loads(selected)
        assert [repo['nome'] for repo in result['repos'] if repo['selecionado']] == chosen
        detail = json.loads(request(server, '/api/detalhe/servico/github', session)[2])
        assert len(detail['repos']) == len(chosen)
        assert {repo['nome'] for repo in detail['repos']} == {name.rsplit('/', 1)[-1] for name in chosen}
        too_many = [f'demo/repo-{index}' for index in range(31)]
        assert request(server, '/api/github/selecao', session, 'PUT', {'repos': too_many})[0] == 400
    finally:
        server.shutdown(); server.server_close()


def test_demo_server_tem_paridade_com_web_demo(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        session = cookie.split(';')[0]
        request(server, '/api/privacidade', session, 'PUT', {'logs': True})
        demo_path = Path(__file__).parents[1] / 'web' / 'demo'
        def conferir(backend, prisma):
            if isinstance(prisma, dict):
                assert isinstance(backend, dict) and backend.keys() == prisma.keys()
                for key in prisma:
                    conferir(backend[key], prisma[key])
            elif isinstance(prisma, list):
                assert isinstance(backend, list) and len(backend) == len(prisma)
                for atual, esperado in zip(backend, prisma):
                    conferir(atual, esperado)
        for service in ('github', 'render', 'vercel'):
            fixture = json.loads((demo_path / f'{service}.json').read_text(encoding='utf-8'))
            result = json.loads(request(server, f'/api/detalhe/servico/{service}', session)[2])
            conferir(result, fixture)
    finally:
        server.shutdown(); server.server_close()


def test_rotas_de_selecao_github(tmp_path):
    class GitHubFake:
        id = 'github'
        def __init__(self): self.selected = []
        def lista_repositorios(self): return {'repos': [{'nome': 'pedro/demo', 'privado': True, 'ultimo_push_em': None, 'selecionado': False}], 'total': 1, 'limite_selecao': 30}
        def salvar_selecao(self, repos): self.selected = repos; return repos
    github = GitHubFake()
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    collector = SimpleNamespace(adapters=[github], definir_cliente_conectado=lambda conectado: None)
    server = criar(config, Store(), collector=collector)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        session = cookie.split(';')[0]
        status, _, body = request(server, '/api/github/repositorios', session)
        assert status == 200
        assert json.loads(body)['total'] == 1
        status, _, body = request(server, '/api/github/selecao', session, 'PUT', {'repos': ['pedro/demo']})
        assert status == 200
        assert json.loads(body) == {'repos': ['pedro/demo']}
    finally:
        server.shutdown()
        server.server_close()


def test_estado_reflete_ci_vermelho_do_github(tmp_path):
    from datetime import datetime, timezone
    from hub.state import Bloco
    store = Store()
    store.set('github', Bloco('ok', datetime.now(timezone.utc).isoformat(), {'status': 'erro', 'resumo': '2 PRs abertos · CI vermelho'}))
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    collector = SimpleNamespace(adapters=[], definir_cliente_conectado=lambda conectado: None)
    server = criar(config, store, collector=collector)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        estado = json.loads(request(server, '/api/estado', cookie.split(';')[0])[2])
        github = next(item for item in estado['servicos']['valor'] if item['id'] == 'github')
        assert github['status'] == 'erro'
    finally:
        server.shutdown()
        server.server_close()


def _supabase_fixture(url, headers):
    from urllib.parse import urlparse
    path = urlparse(url).path
    parts = path.split('/projects/', 1)[1].split('/')
    ref = parts[0]
    projects = {
        'proj-dev-demo': {'ref': ref, 'name': 'Projeto de desenvolvimento', 'status': 'ACTIVE_HEALTHY', 'compute': 'micro'},
        'proj-prod-demo': {'ref': ref, 'name': 'Projeto de produção', 'status': 'ACTIVE_UNHEALTHY', 'compute': 'micro'},
    }
    endpoint = '/'.join(parts[1:])
    if not endpoint: value = projects[ref]
    elif endpoint == 'health': value = []
    elif endpoint == 'advisors/security': value = {'lints': []}
    elif endpoint == 'database/backups': value = {'backups': []}
    elif endpoint == 'database/migrations': value = []
    elif endpoint == 'config/disk/util': value = {'metrics': {}}
    elif endpoint == 'analytics/endpoints/metrics': value = ''
    else: raise AssertionError(path)
    return 200, value


def _supabase_server(tmp_path):
    from hub.adapters.supabase import SupabaseAdapter
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    adapter = SupabaseAdapter(token='fake-token', project_refs=['proj-dev-demo', 'proj-prod-demo'], fetch=_supabase_fixture)
    collector = SimpleNamespace(adapters=[adapter], definir_cliente_conectado=lambda conectado: None)
    server = criar(config, Store(), collector=collector)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    _, cookie, _ = request(server, '/?t=qr-demo-token')
    return server, cookie.split(';')[0]


def test_detalhe_projeto_por_ref(tmp_path):
    server, session = _supabase_server(tmp_path)
    try:
        status, _, body = request(server, '/api/detalhe/servico/supabase?projeto=proj-prod-demo', session)
        detail = json.loads(body)
        assert status == 200
        assert detail['projeto_ref'] == 'proj-prod-demo'
        assert detail['projetos_disponiveis'] == [
            {'ref': 'proj-dev-demo', 'nome': 'Projeto de desenvolvimento'},
            {'ref': 'proj-prod-demo', 'nome': 'Projeto de produção'},
        ]
        assert detail['projeto'] == 'Projeto de produção'
    finally:
        server.shutdown(); server.server_close()


def test_ref_desconhecido_404(tmp_path):
    server, session = _supabase_server(tmp_path)
    try:
        status, _, _ = request(server, '/api/detalhe/servico/supabase?projeto=ref-inventada', session)
        assert status == 404
    finally:
        server.shutdown(); server.server_close()


def test_supabase_sem_ref_abre_primeiro_projeto(tmp_path):
    server, session = _supabase_server(tmp_path)
    try:
        status, _, body = request(server, '/api/detalhe/servico/supabase', session)
        detail = json.loads(body)
        assert status == 200
        assert detail['projeto_ref'] == 'proj-dev-demo'
    finally:
        server.shutdown(); server.server_close()


def test_token_do_qr_gera_cookie(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        status, cookie, _ = request(server, '/?t=qr-demo-token')
        assert status == 200
        assert cookie and 'hub_sessao=' in cookie
    finally:
        server.shutdown()
        server.server_close()


def test_raiz_sem_query_abre_index_com_sessao_valida(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        status, _, body = request(server, '/', cookie.split(';')[0])
        assert status == 200
        assert b'<!doctype html>' in body.lower()
    finally:
        server.shutdown()
        server.server_close()


def test_token_na_url_serve_painel(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        status, cookie, body = request(server, '/?t=qr-demo-token')
        index_path = Path(__file__).parents[1] / 'web' / 'index.html'
        assert status == 200
        assert body == index_path.read_bytes()
        assert cookie and 'hub_sessao=' in cookie
    finally:
        server.shutdown(); server.server_close()


def test_cookie_persistente(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        assert 'Max-Age=2592000' in cookie
        assert 'HttpOnly' in cookie
        assert 'SameSite=Lax' in cookie
    finally:
        server.shutdown(); server.server_close()


def test_sem_token_na_url_com_cookie_serve_painel(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        status, _, body = request(server, '/', cookie.split(';')[0])
        index_path = Path(__file__).parents[1] / 'web' / 'index.html'
        assert status == 200
        assert body == index_path.read_bytes()
    finally:
        server.shutdown(); server.server_close()


def test_novo_qr_invalida_o_antigo(tmp_path):
    from hub.session import QrTokenStore
    config = SimpleNamespace(host='127.0.0.1', port=0, token='ignorado', senha='pw', data_dir=tmp_path)
    token_store = QrTokenStore(tmp_path / 'sessao.json')
    token_antigo = token_store.obter('token-antigo-inventado')
    server = criar(config, Store(), demo=True, qr_token_store=token_store)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        token_novo = server.gerar_novo_qr()
        assert token_novo != token_antigo
        assert request(server, f'/?t={token_antigo}')[0] == 401
        assert request(server, f'/?t={token_novo}')[0] == 200
    finally:
        server.shutdown(); server.server_close()


def test_estado_demo_bate_com_contrato(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        status, _, body = request(server, '/api/estado', cookie.split(';')[0])
        value = json.loads(body)
        assert status == 200
        assert {'gerado_em', 'pc', 'cotas', 'foco', 'servicos'} <= value.keys()
        assert len(value['pc']['valor']['cpu']['historico']) == 60
        assert value['foco']['estado'] == 'ok'
        assert value['foco']['valor']['secoes']
        assert len(value['foco']['valor']['secoes']) == 2
    finally:
        server.shutdown()
        server.server_close()


def test_layout_roundtrip(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        session = cookie.split(';')[0]
        value = {'versao': 1, 'blocos': [{'id': 'cpu', 'visivel': True, 'ordem': 1}]}
        assert request(server, '/api/layout', session, 'PUT', value)[0] == 200
        assert json.loads(request(server, '/api/layout', session)[2]) == value
    finally:
        server.shutdown()
        server.server_close()


def test_privacidade_oculta_logs_por_padrao(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        session = cookie.split(';')[0]
        detail = json.loads(request(server, '/api/detalhe/servico/render', session)[2])
        assert detail['logs'] is None
        assert detail['logs_privados'] is True
    finally:
        server.shutdown()
        server.server_close()

def test_todos_os_detalhes_demo_cobrem_o_contrato(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        session = cookie.split(';')[0]
        for provider in ('claude', 'codex', 'antigravity', 'outras'):
            status, _, body = request(server, f'/api/detalhe/cota/{provider}', session)
            detail = json.loads(body)
            assert status == 200
            assert {'id', 'nome', 'estado', 'grupos'} <= detail.keys()
            if provider != 'outras': assert 'plano' in detail
        quotas = json.loads(request(server, '/api/estado', session)[2])['cotas']['valor']
        assert quotas['outras']['total'] == 3
        extras = json.loads(request(server, '/api/detalhe/cota/outras', session)[2])
        assert [group['titulo'] for group in extras['grupos']] == ['Claude Code \u00b7 Fable', 'Codex \u00b7 GPT extra', 'Antigravity \u00b7 Modelos Claude e GPT']
        expected = {
            'github': {'repos', 'prs'},
            'render': {'servicos', 'deploys', 'logs', 'logs_privados'},
            'vercel': {'deploys', 'log_build', 'logs_privados'},
            'supabase': {'projeto', 'projeto_ref', 'projetos_disponiveis', 'status', 'compute', 'ultima_migration', 'ultimo_backup', 'recursos', 'servicos', 'avisos_seguranca'},
        }
        for service, keys in expected.items():
            status, _, body = request(server, f'/api/detalhe/servico/{service}', session)
            assert status == 200
            assert keys <= json.loads(body).keys()
        supabase_demo = json.loads(request(server, '/api/detalhe/servico/supabase', session)[2])
        assert [item['ref'] for item in supabase_demo['projetos_disponiveis']] == ['projeto-principal', 'projeto-dev']
        assert json.loads(request(server, '/api/detalhe/servico/supabase?projeto=projeto-dev', session)[2])['projeto_ref'] == 'projeto-dev'
        estado = json.loads(request(server, '/api/estado', session)[2])
        assert all(item['status'] != 'sem_dados' for item in estado['servicos']['valor'])
        render = json.loads(request(server, '/api/detalhe/servico/render', session)[2])
        assert render['deploys']
        assert render['servicos'][0]['estado'] != 'sem_dados'
    finally:
        server.shutdown()
        server.server_close()


def test_privacidade_controla_somente_logs_no_demo(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        _, cookie, _ = request(server, '/?t=qr-demo-token')
        session = cookie.split(';')[0]
        initial_focus = json.loads(request(server, '/api/estado', session)[2])['foco']
        assert initial_focus['estado'] == 'ok'
        assert len(initial_focus['valor']['secoes']) == 2
        assert json.loads(request(server, '/api/privacidade', session)[2]) == {'logs': False}
        request(server, '/api/privacidade', session, 'PUT', {'foco': False, 'logs': True})
        estado = json.loads(request(server, '/api/estado', session)[2])
        render = json.loads(request(server, '/api/detalhe/servico/render', session)[2])
        assert estado['foco']['estado'] == 'ok'
        assert len(estado['foco']['valor']['secoes']) == 2
        assert render['logs']
        assert render['logs_privados'] is False
        assert json.loads(request(server, '/api/privacidade', session)[2]) == {'logs': True}
    finally:
        server.shutdown()
        server.server_close()


def test_demo_fixture_usa_arquivos_do_repositorio(monkeypatch, tmp_path):
    from hub import demo as demo_data
    from hub.demo import _fixture_prisma
    repo = tmp_path / 'repo'
    local = repo / 'web' / 'demo' / 'github.json'
    external = tmp_path / 'frontend' / 'web' / 'demo' / 'github.json'
    local.parent.mkdir(parents=True)
    external.parent.mkdir(parents=True)
    local.write_text('{"fonte":"repo"}', encoding='utf-8')
    external.write_text('{"fonte":"externa"}', encoding='utf-8')
    monkeypatch.setattr(demo_data, '__file__', str(repo / 'hub' / 'demo.py'))
    assert _fixture_prisma('github') == {'fonte': 'repo'}


def test_estado_pelo_coletor_bate_com_contrato(tmp_path, monkeypatch):
    import time
    from types import SimpleNamespace
    from hub.adapters.pc import PCAdapter
    from hub.adapters.claude_quota import ClaudeQuotaAdapter
    from hub.adapters.codex_quota import CodexQuotaAdapter
    from hub.adapters.agy_quota import AntigravityQuotaAdapter
    from hub.adapters.foco import FocoAdapter
    from hub.collector import Collector
    from hub.state import Store

    class FakePsutil:
        def cpu_times(self): return SimpleNamespace(user=10, system=2, idle=30)
        def virtual_memory(self): return SimpleNamespace(percent=50, used=2**30, total=2**31)
        def net_if_stats(self): return {'eth0': SimpleNamespace(isup=True)}
        def net_io_counters(self, pernic=True): return {'eth0': SimpleNamespace(bytes_recv=100, bytes_sent=50)}
        def disk_usage(self, path): return SimpleNamespace(percent=45)
        def sensors_battery(self): return None
    pc = PCAdapter(intervalo_s=10); pc._psutil = FakePsutil(); pc._monotonic = lambda: 100.0

    class ClaudeFixture(ClaudeQuotaAdapter):
        def _current(self): return {'plano': 'Max', 'grupos': [{'titulo': 'Limites do plano', 'itens': [{'nome': 'S' + chr(101) + 'ss' + chr(227) + 'o', 'pct': 6, 'reinicia_em': None}]}]}
    class CodexFixture(CodexQuotaAdapter):
        def _current(self): return {'plano': 'Plus', 'limites': {'sessao': {'pct': 31, 'reinicia_em': None}, 'semanal': None}, 'extras': []}
    class AgyFixture(AntigravityQuotaAdapter):
        def _current(self): return {'grupos': [{'titulo': 'Modelos Gemini', 'itens': [{'nome': 'S' + chr(101) + 'ss' + chr(227) + 'o', 'pct': 12, 'reinicia_em': None}]}]}
    class ServiceFixture:
        def __init__(self, id): self.id = id; self.intervalo_s = 10; self.timeout_s = 1; self.remoto = False
        def coletar(self): return {'estado': 'ok', 'status': 'ok', 'resumo': 'Fixture local'}
    focus_path = tmp_path / 'foco.md'; focus_path.write_text('\n'.join(['# Semana', '## Prioridades', '- Entrega']), encoding='utf-8')
    adapters = [pc, ClaudeFixture(), CodexFixture(initial_delay_s=999), AgyFixture(initial_delay_s=999), FocoAdapter(focus_path), *[ServiceFixture(name) for name in ('github', 'render', 'vercel', 'supabase')]]
    store = Store(); collector = Collector(adapters, store); collector.iniciar()
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    server = criar(config, store, collector=collector)
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    try:
        deadline = time.monotonic() + 2
        while time.monotonic() < deadline and store.get('foco') is None: time.sleep(.01)
        _, cookie, _ = request(server, '/?t=qr-demo-token'); session = cookie.split(';')[0]
        status, _, body = request(server, '/api/estado', session); value = json.loads(body)
        assert status == 200
        assert value['foco']['valor']['secoes'][0]['itens'][0]['texto'] == 'Entrega'
        assert 'estado' not in value['foco']['valor']
        providers = {item['id']: item for item in value['cotas']['valor']['provedores']}
        assert providers['claude']['pct'] == 6 and providers['codex']['pct'] == 31 and providers['antigravity']['pct'] == 12
        assert providers['antigravity']['rotulo'] == 'Sess\u00e3o \u00b7 Gemini'
        assert providers['claude']['plano'] == 'Max' and providers['codex']['plano'] == 'Plus' and providers['antigravity']['plano'] is None
        assert len(value['pc']['valor']['internet']['hist_down']) == 60
        assert value['servicos']['valor'][0]['resumo'] == 'Fixture local'
    finally:
        collector.parar(); server.shutdown(); server.server_close()
