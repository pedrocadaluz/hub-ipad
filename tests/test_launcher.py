from types import SimpleNamespace
from pathlib import Path

from hub import launcher


def test_main_preserva_integracoes_ao_escolher_porta(monkeypatch):
    integracoes = {'HUB_GITHUB_TOKEN': 'ghp-demo'}
    config = SimpleNamespace(data_dir=Path('dados'), secrets_file=Path('segredos'), host='127.0.0.1', port=8787, token='qr', senha='pw', integracoes=integracoes)
    captured = {}
    monkeypatch.setattr(launcher.config_module, 'load', lambda: config)
    monkeypatch.setattr(launcher, 'descobrir_ip_privado', lambda: '127.0.0.1')
    monkeypatch.setattr(launcher, 'porta_livre', lambda *args: 8790)
    monkeypatch.setattr(launcher, 'rede_publica_windows', lambda: False)
    monkeypatch.setattr(launcher, 'Store', lambda: object())
    monkeypatch.setattr(launcher, 'criar', lambda cfg, *args, **kwargs: captured.setdefault('config', cfg))
    monkeypatch.setattr(launcher, 'abrir_janela', lambda *args, **kwargs: None)
    launcher.main([])
    assert captured['config'].integracoes is integracoes
