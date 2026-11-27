import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

import pytest


REPO = Path(__file__).resolve().parents[1]


def powershell(code, **env):
    return subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command', "$ErrorActionPreference='Stop'; " + code],
                          env={**os.environ, **env}, check=True, capture_output=True,
                          text=True).stdout.strip()


def test_script_substitui_atalhos_bat_por_pythonw_com_identidade_e_argumentos():
    with tempfile.TemporaryDirectory(dir=REPO) as pasta:
        powershell("$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LINK); "
                   "$s.TargetPath=$env:BAT; $s.Save()",
                   LINK=str(Path(pasta) / 'Hub iPad.lnk'), BAT=str(REPO / 'Hub iPad.bat'))
        for _ in range(2):
            subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                            str(REPO / 'scripts/criar-atalhos.ps1'), '-Destino', pasta],
                           check=True, capture_output=True)
        assert sorted(p.name for p in Path(pasta).iterdir()) == ['Hub iPad - Desligar.lnk', 'Hub iPad.lnk']
        for nome, args in [('Hub iPad', '-m hub.painel'), ('Hub iPad - Desligar', '-m hub.painel --desligar')]:
            dados = json.loads(powershell(
                "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:LINK); "
                "$f=(New-Object -ComObject Shell.Application).Namespace($env:PASTA); "
                "@{alvo=$s.TargetPath; args=$s.Arguments; icone=$s.IconLocation; "
                "pasta=$s.WorkingDirectory; estilo=$s.WindowStyle; "
                "aumid=$f.ParseName($env:NOME).ExtendedProperty('System.AppUserModel.ID')} | ConvertTo-Json",
                LINK=str(Path(pasta) / (nome + '.lnk')), PASTA=pasta, NOME=nome + '.lnk'))
            assert Path(dados['alvo']) == Path(sys.executable).with_name('pythonw.exe')
            assert dados['args'] == args
            assert dados['icone'].split(',')[0] == str(REPO / 'assets/hub.ico')
            assert dados['pasta'] == str(REPO)
            assert dados['estilo'] == 1
            assert dados['aumid'] == 'Hub.iPad.Painel'


def test_resolve_pythonw_ignora_windowsapps_e_exige_executavel_irmao(tmp_path):
    (tmp_path / 'python.exe').write_bytes(b'executavel ficticio sem pythonw irmao')
    (tmp_path / 'WindowsApps').mkdir()
    for nome in ('python.exe', 'pythonw.exe'):
        (tmp_path / 'WindowsApps' / nome).write_bytes(b'executavel ficticio')
    resultado = powershell(
        ". ./scripts/python.ps1; function Test-HubPython($Caminho) { return $true }; "
        "Resolve-HubPythonw -Candidatos @($env:FALSO, $env:AUSENTE, $env:PYTHON)",
        FALSO=str(tmp_path / 'WindowsApps/python.exe'), AUSENTE=str(tmp_path / 'python.exe'), PYTHON=sys.executable)
    assert Path(resultado) == Path(sys.executable).with_name('pythonw.exe')


def test_resolve_pythonw_recusa_python_antigo():
    resultado = powershell(
        ". ./scripts/python.ps1; function Test-HubPython($Caminho) { return $false }; "
        "try { Resolve-HubPythonw -Candidatos @($env:PYTHON); exit 2 } catch { 'indisponivel' }",
        PYTHON=sys.executable)
    assert resultado == 'indisponivel'


def test_falha_do_interop_avisa_e_preserva_os_dois_atalhos():
    with tempfile.TemporaryDirectory(dir=REPO) as pasta:
        resultado = powershell(
            "Add-Type 'public static class HubShortcutProperties { "
            "public static void SetAppId(string path, string id) { throw new System.Exception(\"falha simulada\"); } }'; "
            "& ./scripts/criar-atalhos.ps1 -Destino $env:PASTA", PASTA=pasta)
        assert 'Atalho criado sem AppUserModelID' in resultado
        assert len(list(Path(pasta).glob('*.lnk'))) == 2


@pytest.mark.parametrize(('acao', 'esperado'), [('painel', '-m hub.painel'), ('desligar', '-m hub.painel --desligar')])
def test_argumentos_do_atalho(acao, esperado):
    assert powershell(f". ./scripts/python.ps1; Get-HubArgumentos {acao}") == esperado


def test_icone_tem_todos_os_tamanhos_do_windows():
    dados = (REPO / 'assets/hub.ico').read_bytes()
    n = struct.unpack_from('<H', dados, 4)[0]
    tamanhos = {dados[6 + i * 16] or 256 for i in range(n)}
    assert {16, 24, 32, 48, 64, 128, 256} <= tamanhos
