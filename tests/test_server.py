import http.client
import json
import threading
from pathlib import Path
from types import SimpleNamespace

from hub.server import criar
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


def test_token_do_qr_gera_cookie(tmp_path):
    server, _ = setup_server(tmp_path)
    try:
        status, cookie, _ = request(server, '/?t=qr-demo-token')
        assert status == 200
        assert cookie and 'hub_sessao=' in cookie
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
        assert value['foco']['estado'] == 'oculto'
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

