from pathlib import Path
from datetime import datetime, timezone
import json
import threading
from types import SimpleNamespace

from hub.adapters.foco import FocoAdapter
from hub.server import criar
from hub.state import Bloco, Store


def test_foco_remove_markdown(tmp_path):
    path = tmp_path / 'foco.md'
    path.write_text('''---\nsemana: 2026-11-09 a 2026-11-15\n---\n# TÃ­tulo original\n## As 4 linhas fixas\n1. GPE / **Mobile**\n   - App: `v3` [[release]]\n''', encoding='utf-8')
    result = FocoAdapter(path=path).coletar()
    assert result['valor']['titulo'] == 'Foco da semana: 09/11 (seg) a 15/11 (dom)'
    assert result['valor']['semana'] == '09/11 a 15/11'
    assert result['valor']['secoes'] == [{'titulo': 'As 4 linhas fixas', 'itens': [{'texto': 'GPE / Mobile', 'subitens': ['App: v3 release']}]}]


def test_foco_ignora_citacoes(tmp_path):
    path = tmp_path / 'foco.md'
    path.write_text('## Semana\n> - item citado\n- item real\n> texto de citaÃ§Ã£o\n', encoding='utf-8')
    result = FocoAdapter(path=path).coletar()
    assert result['valor']['secoes'][0]['itens'] == [{'texto': 'item real', 'subitens': []}]


def test_foco_limites(tmp_path):
    path = tmp_path / 'foco.md'
    lines = ['## Tarefas']
    for index in range(21):
        lines.extend([f'- {index}: ' + 'texto comum ' * 30, f'  - subitem {index}'])
    path.write_text('\n'.join(lines), encoding='utf-8')
    items = FocoAdapter(path=path).coletar()['valor']['secoes'][0]['itens']
    flattened = [text for item in items for text in [item['texto'], *item['subitens']]]
    assert len(flattened) == 40
    assert len(items[0]['texto']) == 300
    assert items[0]['texto'].endswith('...')


def test_foco_arquivo_ausente_sem_dados(tmp_path):
    assert FocoAdapter(path=tmp_path / 'inexistente.md').coletar() == {'estado': 'sem_dados', 'valor': {'titulo': '', 'semana': '', 'secoes': []}}


def test_foco_sempre_visivel(tmp_path):
    store = Store()
    foco = {'titulo': 'Foco da semana: 09/11 (seg) a 15/11 (dom)', 'semana': '09/11 a 15/11', 'secoes': [{'titulo': 'Semana', 'itens': [{'texto': 'Meta', 'subitens': []}]}]}
    store.set('foco', Bloco('ok', datetime.now(timezone.utc).isoformat(), foco))
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    server = criar(config, store)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        import http.client
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port)
        conn.request('GET', '/?t=qr-demo-token')
        response = conn.getresponse()
        cookie = response.getheader('Set-Cookie').split(';')[0]
        response.read(); conn.close()
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port)
        conn.request('PUT', '/api/privacidade', json.dumps({'foco': False, 'logs': True}), {'Cookie': cookie, 'Content-Type': 'application/json'})
        conn.getresponse().read(); conn.close()
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port)
        conn.request('GET', '/api/estado', headers={'Cookie': cookie})
        response = conn.getresponse(); body = json.loads(response.read()); conn.close()
        assert body['foco']['estado'] == 'ok'
        assert body['foco']['valor'] == foco
    finally:
        server.shutdown()
        server.server_close()


def test_foco_sem_configuracao_entrega_contrato_sem_dados(tmp_path):
    config = SimpleNamespace(host='127.0.0.1', port=0, token='qr-demo-token', senha='pw', data_dir=tmp_path)
    server = criar(config, Store())
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        import http.client
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port)
        conn.request('GET', '/?t=qr-demo-token')
        response = conn.getresponse()
        cookie = response.getheader('Set-Cookie').split(';')[0]
        response.read(); conn.close()
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port)
        conn.request('GET', '/api/estado', headers={'Cookie': cookie})
        response = conn.getresponse(); body = json.loads(response.read()); conn.close()
        assert body['foco'] == {'estado': 'sem_dados', 'atualizado_em': None, 'valor': {'titulo': '', 'semana': '', 'secoes': []}}
    finally:
        server.shutdown()
        server.server_close()


def test_foco_mascara_credenciais_em_todos_os_textos(tmp_path):
    token = 'eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.assinatura-ficticia-xyz'
    secret = 'senha-ficticia-para-teste'
    path = tmp_path / 'foco.md'
    path.write_text(f'# token: {token}\n## password=\n- authorization: Bearer {secret}\n', encoding='utf-8')
    value = FocoAdapter(path=path).coletar()['valor']
    flattened = [value['titulo'], *(section['titulo'] for section in value['secoes']), *(item['texto'] for section in value['secoes'] for item in section['itens'])]
    assert token not in str(flattened)
    assert secret not in str(flattened)


def test_foco_recusa_link_e_extensao_nao_permitida(tmp_path, monkeypatch):
    path = tmp_path / 'foco.txt'
    path.write_text('- item', encoding='utf-8')
    original = Path.is_symlink
    monkeypatch.setattr(Path, 'is_symlink', lambda candidate: candidate == path or original(candidate))
    assert FocoAdapter(path=path).coletar()['estado'] == 'sem_dados'
    monkeypatch.setattr(Path, 'is_symlink', original)
    assert FocoAdapter(path=tmp_path).coletar()['estado'] == 'sem_dados'
    invalid = tmp_path / 'foco.json'
    invalid.write_text('- item', encoding='utf-8')
    assert FocoAdapter(path=invalid).coletar()['estado'] == 'sem_dados'
