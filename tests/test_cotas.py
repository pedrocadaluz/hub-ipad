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
    adapter = ClaudeQuotaAdapter(path=path)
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
    codex = CodexQuotaAdapter(root=sessions).coletar()['provedores'][0]
    assert {'id', 'nome', 'plano', 'rotulo', 'pct', 'estado'} <= codex.keys()
    claude_path = tmp_path / 'claude.json'
    claude_path.write_text(json.dumps({'atualizado_em': datetime.now(timezone.utc).isoformat(), 'limites': [{'nome': 'Sessão', 'pct': 62}]}), encoding='utf-8')
    claude = ClaudeQuotaAdapter(path=claude_path).coletar()['provedores'][0]
    assert claude['nome'] == 'Claude Code'
    assert claude['rotulo'] == 'Sessão'
    assert {'id', 'nome', 'plano', 'rotulo', 'pct', 'estado'} <= claude.keys()


def test_antigravity_sem_fonte_publica_devolve_sem_dados():
    assert AntigravityQuotaAdapter().coletar()['estado'] == 'sem_dados'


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
