import json

from hub import controle


def test_endereco_so_le_sessao_e_nao_cria_token(tmp_path):
    assert controle.endereco_atual(tmp_path, {'porta': 8790}, '192.168.1.2') is None
    assert not (tmp_path / 'sessao.json').exists()
    (tmp_path / 'sessao.json').write_text(json.dumps({'token': 'qr-ficticio'}))
    assert controle.endereco_atual(tmp_path, {'porta': 8790}, '192.168.1.2') == 'http://192.168.1.2:8790/?t=qr-ficticio'
    assert controle.endereco_atual(tmp_path, {'porta': 8790, 'ip': '192.168.1.3'}, None) == 'http://192.168.1.3:8790/?t=qr-ficticio'
    (tmp_path / 'sessao.json').write_text('{')
    assert controle.endereco_atual(tmp_path, {'porta': 8790}, '192.168.1.2') is None


def test_iniciar_usa_pythonw_destacado_e_reutiliza_estado(monkeypatch, tmp_path):
    chamadas = []
    estados = iter([None, {'pid': 123, 'porta': 8790}])
    monkeypatch.setattr(controle, 'estado', lambda pasta: next(estados))
    monkeypatch.setattr(controle.subprocess, 'Popen', lambda args, **kwargs: chamadas.append((args, kwargs)))
    assert controle.iniciar(tmp_path)['pid'] == 123
    assert chamadas[0][0][-2:] == ['-m', 'hub.servico']
    assert chamadas[0][0][0].endswith('pythonw.exe')
    assert chamadas[0][1]['creationflags'] & controle.subprocess.DETACHED_PROCESS
    assert chamadas[0][1]['cwd'] == controle.REPO
    monkeypatch.setattr(controle, 'estado', lambda pasta: {'pid': 123})
    assert controle.iniciar(tmp_path) == {'pid': 123}
    assert len(chamadas) == 1
