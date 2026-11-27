from pathlib import Path
import socket
import subprocess
from types import SimpleNamespace

from hub import launcher
from hub.session import QrTokenStore


def test_main_preserva_integracoes_ao_escolher_porta(monkeypatch, tmp_path):
    integracoes = {'HUB_GITHUB_TOKEN': 'ghp-demo'}
    config = SimpleNamespace(data_dir=tmp_path / 'dados', secrets_file=Path('segredos'), host='127.0.0.1', port=8787, token='qr', senha='pw', integracoes=integracoes)
    captured = {}
    monkeypatch.setattr(launcher.config_module, 'load', lambda: config)
    monkeypatch.setattr(launcher, 'descobrir_ip_privado', lambda: '127.0.0.1')
    monkeypatch.setattr(launcher, 'porta_livre', lambda *args: 8790)
    executar_original = subprocess.run
    def impedir_consulta_perfil(comando, *args, **kwargs):
        if any('Get-NetConnectionProfile' in str(item) for item in comando):
            raise AssertionError('não deve consultar o perfil de rede')
        return executar_original(comando, *args, **kwargs)
    monkeypatch.setattr(subprocess, 'run', impedir_consulta_perfil)
    monkeypatch.setattr(launcher, 'Store', lambda: object())
    monkeypatch.setattr(launcher, 'criar', lambda cfg, *args, **kwargs: captured.setdefault('config', cfg))
    monkeypatch.setattr(launcher, 'abrir_janela', lambda *args, **kwargs: None)
    launcher.main([])
    assert captured['config'].integracoes is integracoes
def test_main_reutiliza_token_persistido_e_entrega_store_ao_servidor(monkeypatch, tmp_path):
    integracoes = {'HUB_GITHUB_TOKEN': 'ghp-demo'}
    data_dir = tmp_path / 'hub-ipad'
    token_store = QrTokenStore(data_dir / 'sessao.json')
    token_store.obter('token-persistido')
    config = SimpleNamespace(data_dir=data_dir, secrets_file=Path('segredos'), host='127.0.0.1', port=8787, token='token-config', senha='pw', integracoes=integracoes)
    captured = {}
    monkeypatch.setattr(launcher.config_module, 'load', lambda: config)
    monkeypatch.setattr(launcher, 'descobrir_ip_privado', lambda: '127.0.0.1')
    monkeypatch.setattr(launcher, 'porta_livre', lambda *args: 8790)
    monkeypatch.setattr(launcher, 'Store', lambda: object())
    monkeypatch.setattr(launcher, 'criar', lambda cfg, *args, **kwargs: captured.update(config=cfg, kwargs=kwargs))
    monkeypatch.setattr(launcher, 'abrir_janela', lambda *args, **kwargs: captured.update(window=args, window_kwargs=kwargs))

    launcher.main(['--demo'])

    assert captured['config'].token == 'token-persistido'
    assert captured['kwargs']['qr_token_store'].path == data_dir / 'sessao.json'
    assert captured['kwargs']['local_ip'] == '127.0.0.1'
    assert captured['window'][2] == 'token-persistido'


def test_endereco_qr_contem_ip_porta_e_token():
    assert launcher.endereco_qr('192.168.1.12', 8901, 'token-demo') == 'http://192.168.1.12:8901/?t=token-demo'


def test_porta_ocupada_escolhe_outra():
    with socket.socket() as listener:
        listener.bind(('127.0.0.1', 0))
        listener.listen()
        porta = listener.getsockname()[1]
        assert launcher.porta_livre(porta, '127.0.0.1') > porta
