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


def test_validar_arquivo_foco_exige_arquivo_regular_md_ou_txt(tmp_path):
    from hub.config import arquivo_foco_valido
    markdown = tmp_path / 'foco.md'
    text = tmp_path / 'foco.txt'
    invalid = tmp_path / 'foco.json'
    markdown.write_text('fixture', encoding='utf-8')
    text.write_text('fixture', encoding='utf-8')
    invalid.write_text('fixture', encoding='utf-8')
    assert arquivo_foco_valido(markdown)
    assert arquivo_foco_valido(text)
    assert not arquivo_foco_valido(tmp_path)
    assert not arquivo_foco_valido(invalid)
    assert not arquivo_foco_valido(tmp_path / 'ausente.md')


def test_config_ignora_caminho_de_foco_invalido(monkeypatch, tmp_path):
    from hub import config
    monkeypatch.setenv('APPDATA', str(tmp_path))
    monkeypatch.setenv('HUB_FOCO_ARQUIVO', str(tmp_path))
    monkeypatch.setattr(config, 'ler_segredos', lambda _: {})
    loaded = config.load()
    assert 'HUB_FOCO_ARQUIVO' not in loaded.integracoes
