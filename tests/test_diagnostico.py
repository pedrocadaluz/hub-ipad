import json

from hub.adapters.api import ApiAdapter
from hub.launcher import habilitar_diagnostico


def test_diagnostico_nao_grava_valores_reais(tmp_path):
    log = tmp_path / 'diagnostico.log'
    token = 'TOKEN-FICTICIO-SECRETO'
    projeto = 'projeto-ficticio-secreto'

    def fetch(url, headers):
        assert headers['Authorization'] == f'Bearer {token}'
        return 200, {'name': projeto, 'mensagem': 'corpo secreto'}

    adapter = ApiAdapter('supabase', token, fetch=fetch)
    adapter.habilitar_diagnostico(log)

    adapter._get_json(f'https://api.supabase.com/v1/projects/{projeto}/health?services=auth')

    linha = json.loads(log.read_text(encoding='utf-8').splitlines()[0])
    assert linha['adaptador'] == 'supabase'
    assert linha['endpoint'] == '/projects/{ref}/health'
    assert linha['status'] == 200
    assert isinstance(linha['duracao_ms'], int)
    assert all(valor not in log.read_text(encoding='utf-8') for valor in (token, projeto, 'corpo secreto', 'services=auth'))


def test_diagnostico_desligado_por_padrao(tmp_path):
    log = tmp_path / 'diagnostico.log'
    adapter = ApiAdapter('github', 'fake', fetch=lambda *_: (200, {}))

    adapter._get_json('https://api.github.com/user/repos')

    assert not log.exists()


def test_diagnostico_registra_classe_da_excecao_sem_mensagem(tmp_path):
    log = tmp_path / 'diagnostico.log'

    def fetch(*_):
        raise TimeoutError('projeto-sensivel token-sensivel')

    adapter = ApiAdapter('supabase', 'token-sensivel', fetch=fetch)
    adapter.habilitar_diagnostico(log)

    try:
        adapter._get_json('https://api.supabase.com/v1/projects/projeto-sensivel/health')
    except RuntimeError:
        pass

    line = log.read_text(encoding='utf-8')
    row = json.loads(line)
    assert row['status'] == 'TimeoutError'
    assert 'token-sensivel' not in line
    assert 'projeto-sensivel' not in line


def test_launcher_so_habilita_diagnostico_com_flag_explicita(tmp_path):
    adapter = ApiAdapter('render', fetch=lambda *_: (200, {}))

    habilitar_diagnostico([adapter], tmp_path, {})
    adapter._get_json('https://api.render.com/v1/services?limit=1')
    assert not (tmp_path / 'diagnostico.log').exists()

    habilitar_diagnostico([adapter], tmp_path, {'HUB_DIAGNOSTICO': '1'})
    adapter._get_json('https://api.render.com/v1/services?limit=1')
    assert (tmp_path / 'diagnostico.log').exists()


def test_diagnostico_de_comando_registra_so_etapa_codigo_e_duracao(tmp_path):
    log = tmp_path / 'diagnostico.log'
    from hub.adapters.diagnostics import DiagnosticLogger
    DiagnosticLogger(log).registrar_comando('codex_quota', 'ler_resposta', 127, 418, None)
    row = json.loads(log.read_text(encoding='utf-8'))
    assert row['adaptador'] == 'codex_quota'
    assert row['etapa'] == 'ler_resposta'
    assert row['codigo_retorno'] == 127
    assert row['duracao_ms'] == 418
    assert set(row) == {'hora', 'adaptador', 'etapa', 'codigo_retorno', 'duracao_ms'}
