import http.client
import json
import threading
from pathlib import Path
from types import SimpleNamespace

from hub.server import criar
from hub.server import tipo_conteudo
from hub.state import Store


def setup_server(tmp_path):
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    server = criar(config, Store(), demo=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def request(server, path, cookie=None, method='GET', body=None):
    conn = http.client.HTTPConnection('127.0.0.1', server.server_port)
    headers = {}
    if cookie:
        headers['Cookie'] = cookie
    if body is not None:
        headers['Content-Type'] = 'application/json'
    conn.request(method, path, json.dumps(body) if body is not None else None, headers)
    response = conn.getresponse()
    result = response.status, response.getheader('Set-Cookie'), response.read()
    conn.close()
    return result


def test_sem_sessao_401(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        assert request(server, '/api/estado')[0] == 401
    finally:
        server.shutdown()
        server.server_close()


def test_svg_tem_mime_type_de_imagem():
    assert tipo_conteudo('.svg') == 'image/svg+xml'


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
            assert {'id', 'nome', 'plano', 'grupos'} <= detail.keys()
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
