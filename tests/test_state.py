from datetime import datetime, timedelta, timezone

from hub.state import Bloco, Store


def test_store_marca_velho_apos_ttl():
    now = datetime.now(timezone.utc)
    store = Store(ttl_s=2, clock=lambda: now + timedelta(seconds=3))
    store.set('pc', Bloco('ok', now.isoformat(), {'cpu': 1}))
    assert store.snapshot()['pc']['estado'] == 'velho'


def test_store_usa_ttl_especifico_do_bloco():
    now = datetime.now(timezone.utc)
    store = Store(ttl_s=15, clock=lambda: now + timedelta(seconds=4))
    store.set('quota', Bloco('ok', now.isoformat(), {}, ttl_s=3))
    assert store.snapshot()['quota']['estado'] == 'velho'
def test_segredos_utf8_com_bom_sao_lidos(tmp_path, monkeypatch):
    from hub.config import load
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('HUB_PORT', '8799')
    monkeypatch.delenv('HUB_GITHUB_TOKEN', raising=False)
    path = tmp_path / 'hub-ipad' / 'segredos.env'
    path.parent.mkdir()
    path.write_text('\ufeffHUB_GITHUB_TOKEN=token-inventado\n', encoding='utf-8')
    config = load()
    assert config.port == 8799
    assert config.integracoes['HUB_GITHUB_TOKEN'] == 'token-inventado'
