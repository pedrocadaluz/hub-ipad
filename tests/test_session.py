import getpass
import json
import os
from pathlib import Path
import stat
import subprocess

from hub.session import QrTokenStore


def test_token_estavel_entre_execucoes(tmp_path):
    path = tmp_path / 'sessao.json'
    first = QrTokenStore(path).obter('token-inicial-inventado')
    reopened = QrTokenStore(path).obter('token-aleatorio-da-proxima-execucao')
    assert reopened == first
    assert json.loads(path.read_text(encoding='utf-8')) == {'token': first}


def test_novo_qr_atualiza_token_persistido(tmp_path):
    path = tmp_path / 'sessao.json'
    store = QrTokenStore(path)
    antigo = store.obter('token-inicial-inventado')
    novo = store.gerar_novo()
    assert novo != antigo
    assert QrTokenStore(path).obter() == novo


def test_sessao_restringe_permissoes_ao_usuario(tmp_path):
    path = tmp_path / 'sessao.json'
    QrTokenStore(path).obter('token-inicial-inventado')
    if os.name == 'nt':
        result = subprocess.run(['icacls', str(path)], capture_output=True, text=True, check=False)
        assert result.returncode == 0
        assert getpass.getuser().lower() in result.stdout.lower()
        assert '(F)' in result.stdout
        assert 'BUILTIN\\Users' not in result.stdout
    else:
        assert stat.S_IMODE(Path(path).stat().st_mode) == 0o600
