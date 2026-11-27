import json
import io
import subprocess
import sys
from datetime import datetime, timedelta, timezone

from hub.adapters.claude_quota import ClaudeQuotaAdapter
from hub.adapters.codex_quota import extrair_limites
from hub.adapters.codex_quota import CodexQuotaAdapter
from hub.adapters.agy_quota import AntigravityQuotaAdapter
from hub.adapters.foco import FocoAdapter
from hub.statusline.hub_statusline import processar
from hub.statusline import hub_statusline


def test_claude_statusline_stale_e_sem_dados(tmp_path):
    path = tmp_path / 'rates.json'
    adapter = ClaudeQuotaAdapter(path=path, initial_delay_s=999)
    assert adapter.coletar()['estado'] == 'sem_dados'
    path.write_text(json.dumps({'atualizado_em': (datetime.now(timezone.utc) - timedelta(minutes=16)).isoformat(), 'limites': []}))
    assert adapter.coletar()['estado'] == 'velho'


def test_statusline_persiste_somente_percentuais_e_repasses_saida(tmp_path):
    path = tmp_path / 'rates.json'
    raw = {'rate_limits': {'five_hour': {'used_percentage': 23.5, 'resets_at': 2000000000}, 'seven_day': {'used_percentage': 41, 'resets_at': 2000000100}}, 'workspace': {'current_dir': 'privado'}, 'prompt': 'privado'}
    output = processar(json.dumps(raw), path, anterior='linha anterior')
    saved = json.loads(path.read_text())
    assert output == 'linha anterior'
    assert saved['limites'][0]['pct'] == 23.5
    assert 'workspace' not in path.read_text() and 'prompt' not in path.read_text()


def test_codex_extrai_limites_de_fixture():
    fixture = {'type': 'event_msg', 'payload': {'type': 'token_count', 'info': {'rate_limits': {'primary': {'used_percent': 35, 'resets_at': 2000000000}, 'secondary': {'used_percent': 12, 'resets_at': 2000000100}}}}}
    assert extrair_limites(json.dumps(fixture))['sessao']['pct'] == 35


def test_adaptadores_de_cota_expoem_provedor_padronizado(tmp_path):
    sessions = tmp_path / 'codex'
    sessions.mkdir()
    (sessions / 'session.jsonl').write_text(json.dumps({'payload': {'info': {'rate_limits': {'primary': {'used_percent': 35}}}}}) + '\n')
    codex = CodexQuotaAdapter(root=sessions, initial_delay_s=999).coletar()
    codex = codex['valor']['provedores'][0]
    assert {'id', 'nome', 'plano', 'rotulo', 'pct', 'estado'} <= codex.keys()
    claude_path = tmp_path / 'claude.json'
    claude_path.write_text(json.dumps({'atualizado_em': datetime.now(timezone.utc).isoformat(), 'limites': [{'nome': 'Sessão', 'pct': 62}]}), encoding='utf-8')
    claude = ClaudeQuotaAdapter(path=claude_path, initial_delay_s=999).coletar()['valor']['provedores'][0]
    assert claude['nome'] == 'Claude Code'
    assert claude['rotulo'] == 'Sessão'
    assert {'id', 'nome', 'plano', 'rotulo', 'pct', 'estado'} <= claude.keys()


def test_antigravity_sem_fonte_publica_devolve_sem_dados():
    assert AntigravityQuotaAdapter(initial_delay_s=999).coletar()['estado'] == 'sem_dados'


def test_foco_fica_disponivel_sem_privacidade(tmp_path):
    path = tmp_path / 'foco.md'
    path.write_text('- item um\n- item dois\n')
    adapter = FocoAdapter(path=path)
    assert adapter.coletar()['estado'] == 'ok'
    assert adapter.coletar()['valor']['secoes'][0]['itens'] == [
        {'texto': 'item um', 'subitens': []}, {'texto': 'item dois', 'subitens': []},
    ]


def test_foco_sem_arquivo_configurado_devolve_sem_dados():
    assert FocoAdapter(path=None).coletar() == {'estado': 'sem_dados', 'valor': {'titulo': '', 'semana': '', 'secoes': []}}


def test_statusline_ignora_variavel_de_comando_anterior(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setenv('HUB_STATUSLINE_ANTERIOR', 'comando-nao-deve-executar')
    monkeypatch.setattr(subprocess, 'run', lambda *args, **kwargs: calls.append(args))
    monkeypatch.setattr(sys, 'stdin', io.StringIO('{}'))
    monkeypatch.setattr(sys, 'stdout', io.StringIO())
    monkeypatch.setattr('pathlib.Path.home', lambda: tmp_path)

    hub_statusline.main([])

    assert calls == []


def test_statusline_le_saida_anterior_de_arquivo_argumentado(monkeypatch, tmp_path):
    previous = tmp_path / 'statusline.txt'
    previous.write_text('uso anterior: 42%', encoding='utf-8')
    monkeypatch.setattr(sys, 'stdin', io.StringIO('{}'))
    output = io.StringIO()
    monkeypatch.setattr(sys, 'stdout', output)
    monkeypatch.setattr('pathlib.Path.home', lambda: tmp_path)

    hub_statusline.main(['--anterior', str(previous)])

    assert output.getvalue().strip() == 'uso anterior: 42%'


def test_codex_ignora_eventos_nulos_e_aceita_limite_secundario_nulo():
    assert extrair_limites(json.dumps({'payload': {'info': None}})) is None
    assert extrair_limites(json.dumps({'payload': {'info': {'rate_limits': {'primary': None, 'secondary': {'used_percent': 33, 'resets_at': 2000000000}}}}})) == {
        'semanal': {'pct': 33.0, 'reinicia_em': '2033-05-18T03:33:20+00:00'}
    }


def test_codex_prefere_ultimo_evento_com_limites_validos(tmp_path):
    from hub.adapters.codex_quota import CodexQuotaAdapter
    sessions = tmp_path / 'sessions'; sessions.mkdir()
    path = sessions / 'eventos.jsonl'
    path.write_text('\n'.join([
        json.dumps({'payload': {'info': None}}),
        json.dumps({'payload': {'info': {'rate_limits': {'primary': {'used_percent': 22}}}}}),
        json.dumps({'payload': {'info': None}}),
    ]), encoding='utf-8')
    adapter = CodexQuotaAdapter(root=sessions, initial_delay_s=999)
    assert adapter._fallback_logs()['limites']['sessao']['pct'] == 22


def test_foco_adaptador_separa_estado_do_valor(tmp_path):
    path = tmp_path / 'foco.md'
    path.write_text('\n'.join(['# Foco', '## Semana', '- Entrega']), encoding='utf-8')
    result = FocoAdapter(path=path).coletar()
    assert result == {'estado': 'ok', 'valor': {'titulo': 'Foco', 'semana': '', 'secoes': [{'titulo': 'Semana', 'itens': [{'texto': 'Entrega', 'subitens': []}]}]}}


def test_comando_claude_mapeia_plano_janelas_e_limites_por_modelo():
    from hub.adapters.claude_quota import analisar_claude
    response = {'type': 'control_response', 'response': {'request_id': 'hub-usage', 'response': {
        'subscription_type': 'max', 'rate_limits': {
            'five_hour': {'utilization': 6, 'resets_at': '2030-01-01T00:00:00Z'},
            'seven_day': {'utilization': 48, 'resets_at': '2030-01-07T00:00:00Z'},
            'model_scoped': [{'display_name': 'Fable', 'utilization': 5, 'resets_at': '2030-01-02T00:00:00Z'}]}}}}
    result = analisar_claude(json.dumps(response))
    assert result['plano'] == 'Max'
    assert result['grupos'][0]['itens'][0]['pct'] == 6
    assert result['grupos'][1] == {'titulo': 'Fable', 'itens': [{'nome': 'Semanal', 'pct': 5, 'reinicia_em': '2030-01-02T00:00:00Z'}]}


def test_comando_codex_lida_com_resposta_vazia_e_limites_extras():
    from hub.adapters.codex_quota import analisar_codex
    response = {'id': 2, 'result': {'rateLimits': {'limitId': 'base', 'limitName': None, 'planType': 'plus',
        'primary': {'usedPercent': 31, 'resetsAt': 2000000000}, 'secondary': None},
        'rateLimitsByLimitId': {'base': {'limitName': None, 'primary': {'usedPercent': 31}, 'secondary': None},
                                'fable': {'limitName': 'Fable', 'primary': None, 'secondary': {'usedPercent': 9}}}}}
    result = analisar_codex(json.dumps(response))
    assert result['limites']['sessao']['pct'] == 31
    assert result['extras'][0]['limit_name'] == 'Fable'
    assert result['plano'] == 'Plus'


def test_codex_resposta_app_server_mantem_metadados_fora_dos_limites():
    from copy import deepcopy
    from hub.adapters.codex_quota import analisar_codex
    now = int(datetime.now(timezone.utc).timestamp())
    main = {'limitId': 'codex', 'limitName': None, 'planType': 'plus',
            'normalModelSlug': None, 'credits': {'hasCredits': False, 'unlimited': False, 'balance': '0'},
            'individualLimit': None, 'spendControlReached': False, 'rateLimitReachedType': None,
            'primary': {'usedPercent': 18, 'windowDurationMins': 300, 'resetsAt': now + 3600},
            'secondary': {'usedPercent': 3, 'windowDurationMins': 10080, 'resetsAt': now + 7 * 86400}}
    response = {'id': 2, 'result': {
        'ordinaryUsageAllowed': True, 'rateLimitResetCredits': {'availableCount': 4, 'credits': None}, 'rateLimitUpsell': None,
        'rateLimits': main,
        'rateLimitsByLimitId': {'codex': deepcopy(main), 'fable': {
            'limitId': 'fable', 'limitName': 'Fable', 'primary': None,
            'secondary': {'usedPercent': 9, 'windowDurationMins': 10080, 'resetsAt': now + 7 * 86400}}},
    }}

    result = analisar_codex(json.dumps(response))

    assert result['plano'] == 'Plus'
    assert result['limite_id'] == 'codex'
    assert result['limites'] == {
        'sessao': {'pct': 18, 'reinicia_em': datetime.fromtimestamp(now + 3600, timezone.utc).isoformat()},
        'semanal': {'pct': 3, 'reinicia_em': datetime.fromtimestamp(now + 7 * 86400, timezone.utc).isoformat()},
    }
    assert len(result['extras']) == 1
    assert result['extras'][0]['limit_id'] == 'fable'


def test_codex_current_monta_provedor_e_detalhe_com_resposta_real():
    from hub.adapters.codex_quota import CodexQuotaAdapter, analisar_codex
    now = int(datetime.now(timezone.utc).timestamp())
    response = {'id': 2, 'result': {'rateLimits': {
        'limitId': 'codex', 'limitName': None, 'planType': 'plus',
        'primary': {'usedPercent': 18, 'windowDurationMins': 300, 'resetsAt': now + 3600},
        'secondary': {'usedPercent': 3, 'windowDurationMins': 10080, 'resetsAt': now + 7 * 86400}},
        'rateLimitsByLimitId': {'codex': {'limitId': 'codex', 'planType': 'plus',
            'primary': {'usedPercent': 18, 'windowDurationMins': 300, 'resetsAt': now + 3600},
            'secondary': {'usedPercent': 3, 'windowDurationMins': 10080, 'resetsAt': now + 7 * 86400}}}}}
    adapter = CodexQuotaAdapter(initial_delay_s=999)
    adapter.consultar = lambda: analisar_codex(json.dumps(response))

    provider = adapter.coletar()['valor']['provedores'][0]
    detail = adapter.detalhe()

    assert provider['pct'] == 18 and provider['plano'] == 'Plus'
    assert len(detail['grupos']) == 1
    assert [item['nome'] for item in detail['grupos'][0]['itens']] == ['Sessão', 'Semanal']


def test_codex_ignora_valores_nao_dict_em_limites_do_fallback_e_detalhe():
    from hub.adapters.codex_quota import CodexQuotaAdapter
    adapter = CodexQuotaAdapter(initial_delay_s=999)
    result = {'plano': 'Plus', 'limites': {'sessao': {'pct': 18, 'reinicia_em': None},
              'semanal': 'metadado inesperado', 'limit_id': 'codex', 'limit_name': None,
              'plan_type': 'plus'}, 'extras': []}
    adapter.consultar = lambda: result

    provider = adapter.coletar()['valor']['provedores'][0]
    detail = adapter.detalhe()

    assert provider['pct'] == 18
    assert [item['nome'] for item in detail['grupos'][0]['itens']] == ['Sessão']


def test_comando_antigravity_converte_remaining_fraction_e_reset_zero():
    from hub.adapters.agy_quota import analisar_antigravity
    response = {'command': {'data': {'groups': [
        {'name': 'Gemini Models', 'buckets': [{'id': 'gem', 'name': 'Gemini', 'window': '5h', 'remaining_fraction': 0.88, 'reset_time': '1970-01-01T00:00:00Z'}]},
        {'name': 'Claude and GPT models', 'buckets': [{'id': 'claude', 'name': 'Claude', 'window': 'weekly', 'remaining_fraction': 0.5, 'reset_time': '2030-01-01T00:00:00Z'}]},
    ]}}}
    result = analisar_antigravity(json.dumps(response))
    assert result['grupos'][0]['titulo'] == 'Modelos Gemini'
    assert result['grupos'][0]['itens'][0]['pct'] == 12
    assert result['grupos'][0]['itens'][0]['reinicia_em'] is None
    assert result['grupos'][1]['titulo'] == 'Modelos Claude e GPT'


def test_fixtures_de_protocolo_dos_comandos_oficiais():
    from pathlib import Path
    from hub.adapters.claude_quota import analisar_claude
    from hub.adapters.codex_quota import analisar_codex
    from hub.adapters.agy_quota import analisar_antigravity
    fixtures = Path(__file__).parent / 'fixtures'
    claude = analisar_claude((fixtures / 'claude_usage.jsonl').read_text(encoding='utf-8'))
    codex = analisar_codex((fixtures / 'codex_app_server.jsonl').read_text(encoding='utf-8'))
    agy = analisar_antigravity((fixtures / 'antigravity_usage.json').read_text(encoding='utf-8'))
    assert claude['grupos'][1]['titulo'] == 'Fable'
    assert codex['extras'][0]['limit_name'] == 'Fable'
    assert agy['grupos'][0]['itens'][0]['pct'] == 0


def test_subprocess_encerrado_apos_resposta_parcial_no_timeout(monkeypatch):
    from subprocess import TimeoutExpired
    from hub.adapters.claude_quota import ClaudeQuotaAdapter
    payload = json.dumps({'type': 'control_response', 'response': {'request_id': 'hub-usage', 'response': {
        'subscription_type': 'max', 'rate_limits': {'five_hour': {'utilization': 6}}}}})
    calls = {}
    class Process:
        returncode = None
        def communicate(self, input=None, timeout=None):
            if input is not None: calls['stdin'] = input
            calls.setdefault('timeouts', []).append(timeout)
            raise TimeoutExpired('claude', timeout, output=payload.encode())
        def poll(self): return None if not calls.get('killed') else -9
        def kill(self): calls['killed'] = True
        def wait(self, timeout=None): return -9
    def popen(args, **kwargs):
        calls['args'] = args; calls['kwargs'] = kwargs
        return Process()
    monkeypatch.setattr('subprocess.Popen', popen)
    monkeypatch.setattr('shutil.which', lambda name: name + '.exe')
    adapter = ClaudeQuotaAdapter()
    adapter._executar()
    assert adapter._result['grupos'][0]['itens'][0]['pct'] == 6
    assert calls['args'][0] == 'claude.exe'
    assert calls['kwargs']['shell'] is False
    assert calls['timeouts'][0] == adapter.timeout_s
    assert 'get_usage' in calls['stdin']
    assert calls['killed'] is True


def test_codex_app_server_aguarda_initialize_antes_de_enviar_initialized(monkeypatch):
    import queue
    from hub.adapters.codex_quota import executar_codex_app_server
    events = queue.Queue()
    writes = []
    class Stdin:
        def write(self, line):
            message = json.loads(line); writes.append(message)
            if message.get('id') == 1: events.put(json.dumps({'id': 1, 'result': {}}) + '\n')
            if message.get('id') == 2: events.put(json.dumps({'id': 2, 'result': {'rateLimits': {'planType': 'plus', 'primary': {'usedPercent': 18, 'resetsAt': 2000000000}, 'secondary': {'usedPercent': 3, 'resetsAt': 2000000100}}}}) + '\n')
        def flush(self): pass
    class Stdout:
        def __iter__(self): return self
        def __next__(self):
            line = events.get(timeout=1)
            if line is None: raise StopIteration
            return line
    class Process:
        stdin = Stdin(); stdout = Stdout(); returncode = None
        def poll(self): return -9 if getattr(self, 'killed', False) else None
        def kill(self): self.killed = True; events.put(None)
        def wait(self, timeout=None): return -9
    process = Process()
    calls = {}
    monkeypatch.setattr('shutil.which', lambda name: 'C:/fixture/codex.exe')
    def popen(args, **kwargs): calls.update(args=args, kwargs=kwargs); return process
    output = executar_codex_app_server(popen_factory=popen, timeout_s=2)
    assert [message.get('id', message.get('method')) for message in writes] == [1, 'initialized', 2]
    assert json.loads(output)['id'] == 2
    assert calls['args'][0].endswith('codex.exe')
    assert calls['kwargs']['shell'] is False
    assert process.killed


def test_codex_fallback_nao_aceita_arquivo_antigo(tmp_path):
    import os, time
    from hub.adapters.codex_quota import CodexQuotaAdapter
    sessions = tmp_path / 'sessions'; sessions.mkdir()
    source = sessions / 'session.jsonl'
    source.write_text(json.dumps({'payload': {'info': {'rate_limits': {'primary': {'used_percent': 2, 'resets_at': 2000000000}}}}}) + '\n', encoding='utf-8')
    old = time.time() - 3600
    os.utime(source, (old, old))
    adapter = CodexQuotaAdapter(root=sessions, initial_delay_s=999)
    assert adapter._fallback_logs()['_estado'] == 'velho'
    provider = adapter.coletar()['valor']['provedores'][0]
    assert provider['estado'] == 'velho' and provider['pct'] is None


def test_codex_fallback_marca_reinicio_passado_indisponivel(tmp_path):
    from hub.adapters.codex_quota import CodexQuotaAdapter
    sessions = tmp_path / 'sessions'; sessions.mkdir()
    source = sessions / 'session.jsonl'
    source.write_text(json.dumps({'payload': {'info': {'rate_limits': {'primary': {'used_percent': 2, 'resets_at': 1}}}}}) + '\n', encoding='utf-8')
    adapter = CodexQuotaAdapter(root=sessions, initial_delay_s=999)
    result = adapter.coletar()
    assert result['estado'] == 'velho'
    assert result['valor']['provedores'][0]['pct'] is None


def test_statusline_claude_com_reset_passado_fica_velha(tmp_path):
    path = tmp_path / 'claude.json'
    path.write_text(json.dumps({'atualizado_em': datetime.now(timezone.utc).isoformat(), 'limites': [
        {'nome': 'Sess?o', 'pct': 6, 'reinicia_em': '2026-10-28T00:00:00Z'}]}), encoding='utf-8')
    result = ClaudeQuotaAdapter(path=path, initial_delay_s=999).coletar()
    assert result['estado'] == 'velho'
    assert result['valor']['provedores'][0]['pct'] is None


def test_antigravity_main_usa_sessao_zero_do_primeiro_grupo():
    from hub.adapters.agy_quota import AntigravityQuotaAdapter, analisar_antigravity
    from pathlib import Path
    fixture = (Path(__file__).parent / 'fixtures' / 'antigravity_usage.json').read_text(encoding='utf-8')
    adapter = AntigravityQuotaAdapter(initial_delay_s=999)
    adapter._current = lambda: analisar_antigravity(fixture)
    value = adapter.coletar()['valor']['provedores'][0]
    assert value['pct'] == 0
    assert value['rotulo'] == 'Sess\u00e3o \u00b7 Gemini'
    assert value['estado'] == 'ok'
    assert value['plano'] is None
    assert adapter.intervalo_s <= 5
    assert adapter.refresh_intervalo_s == 600


def test_antigravity_inicia_leitura_na_partida_sem_atraso(monkeypatch):
    from pathlib import Path
    fixture = (Path(__file__).parent / 'fixtures' / 'antigravity_usage.json').read_text(encoding='utf-8')
    adapter = AntigravityQuotaAdapter()
    assert adapter.initial_delay_s == 0
    adapter._obter_resposta = lambda: fixture

    first = adapter.coletar()
    assert first['estado'] in ('sem_dados', 'ok')
    worker = adapter._worker
    if worker is not None:
        worker.join(timeout=2)

    second = adapter.coletar()
    assert second['estado'] == 'ok'
    provider = second['valor']['provedores'][0]
    assert provider['pct'] == 0
    assert provider['rotulo'] == 'Sess\u00e3o \u00b7 Gemini'


def test_antigravity_env_garante_userprofile_e_appdata(monkeypatch, tmp_path):
    for var in ('USERPROFILE', 'HOME', 'HOMEDRIVE', 'HOMEPATH', 'APPDATA', 'LOCALAPPDATA'):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setattr('pathlib.Path.home', lambda: tmp_path)

    adapter = AntigravityQuotaAdapter(initial_delay_s=999)
    env = adapter.env()
    assert env['USERPROFILE'] == str(tmp_path)
    assert env['APPDATA'] == str(tmp_path / 'AppData' / 'Roaming')

    calls = {}
    class Process:
        returncode = 0
        def communicate(self, input=None, timeout=None): return '{}', None
        def poll(self): return 0
    monkeypatch.setattr('shutil.which', lambda name: 'agy.exe')
    monkeypatch.setattr('subprocess.Popen', lambda args, **kwargs: calls.update(kwargs) or Process())
    adapter._obter_resposta()
    assert calls['env']['USERPROFILE'] == str(tmp_path)
    assert calls['env']['APPDATA'] == str(tmp_path / 'AppData' / 'Roaming')


def test_antigravity_diagnostico_registra_falhas_sem_saida(monkeypatch, tmp_path):
    log = tmp_path / 'diagnostico.log'
    adapter = AntigravityQuotaAdapter(initial_delay_s=999)
    adapter.habilitar_diagnostico(log)

    monkeypatch.setattr('shutil.which', lambda name: None)
    adapter._executar()

    monkeypatch.setattr('shutil.which', lambda name: 'agy.exe')
    class FailedProcess:
        returncode = 1
        def communicate(self, input=None, timeout=None): return 'SAIDA_SECRETA_RC1', None
        def poll(self): return 1
    monkeypatch.setattr('subprocess.Popen', lambda args, **kwargs: FailedProcess())
    adapter._executar()

    class InvalidProcess:
        returncode = 0
        def communicate(self, input=None, timeout=None): return 'SAIDA_SECRETA_INVALIDA', None
        def poll(self): return 0
    monkeypatch.setattr('subprocess.Popen', lambda args, **kwargs: InvalidProcess())
    adapter._executar()

    lines = [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines()]
    assert len(lines) == 3
    assert lines[0]['adaptador'] == 'agy_quota'
    assert lines[0]['etapa'] == 'resolver_executavel'
    assert lines[0]['classe_excecao'] == 'FileNotFoundError'
    assert isinstance(lines[0]['duracao_ms'], int)

    assert lines[1]['etapa'] == 'ler_resposta'
    assert lines[1]['codigo_retorno'] == 1
    assert lines[1]['classe_excecao'] == 'CommandFailure'
    assert isinstance(lines[1]['duracao_ms'], int)

    assert lines[2]['etapa'] == 'analisar_resposta'
    assert lines[2]['classe_excecao'] == 'RespostaInvalida'
    assert isinstance(lines[2]['duracao_ms'], int)

    raw_log = log.read_text(encoding='utf-8')
    assert 'SAIDA_SECRETA_RC1' not in raw_log
    assert 'SAIDA_SECRETA_INVALIDA' not in raw_log


def test_antigravity_paridade_maestri_e_validacao_numerica():
    from hub.adapters.agy_quota import analisar_antigravity
    payload = {
        'status': 'SUCCESS',
        'command': {'data': {'groups': [
            {'name': 'Gemini Models', 'buckets': [
                {'id': 'gemini-weekly', 'name': 'Gemini', 'window': 'weekly', 'remaining_fraction': 1 - 0.077299535274505615, 'reset_time': '2026-12-03T14:32:15Z'},
                {'id': 'gemini-5h', 'name': 'Gemini', 'window': '5h', 'remaining_fraction': 1 - 0.02170342206954956, 'reset_time': '2026-11-27T01:29:31Z'},
                {'id': 'gemini-bool', 'name': 'Gemini', 'window': '5h', 'remaining_fraction': True, 'reset_time': '2026-11-27T01:29:31Z'},
            ]},
            {'name': 'Claude and GPT models', 'buckets': [
                {'id': '3p-weekly', 'name': 'Claude', 'window': 'weekly', 'remaining_fraction': 1, 'reset_time': '1970-01-01T00:00:00Z'},
                {'id': '3p-5h', 'name': 'Claude', 'window': '5h', 'remaining_fraction': 1.0, 'reset_time': '1970-01-01T00:00:00Z'},
            ]},
        ]}},
    }
    result = analisar_antigravity(json.dumps(payload))
    assert [item['pct'] for item in result['grupos'][0]['itens']] == [8, 2]
    assert [item['pct'] for item in result['grupos'][1]['itens']] == [0, 0]
    assert [item['reinicia_em'] for item in result['grupos'][1]['itens']] == [None, None]
    assert analisar_antigravity(json.dumps({**payload, 'status': 'ERROR'})) is None


def test_codex_diagnostico_registra_etapa_sem_saida_do_protocolo(tmp_path):
    from hub.adapters.codex_quota import CodexQuotaAdapter
    from hub.adapters.command_quota import CommandFailure
    log = tmp_path / 'diagnostico.log'
    adapter = CodexQuotaAdapter(initial_delay_s=999)
    adapter.habilitar_diagnostico(log)
    adapter._obter_resposta = lambda: (_ for _ in ()).throw(CommandFailure('initialize', 'TimeoutError'))
    adapter._executar()
    row = json.loads(log.read_text(encoding='utf-8'))
    assert row['etapa'] == 'initialize'
    assert row['classe_excecao'] == 'TimeoutError'
    assert 'stdout' not in row and 'resetsAt' not in log.read_text(encoding='utf-8')
