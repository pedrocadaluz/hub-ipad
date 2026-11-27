import os
from pathlib import Path
import subprocess
import tempfile


def test_script_cria_dois_atalhos_somente_no_destino_temporario():
    repo = Path.cwd()
    with tempfile.TemporaryDirectory(dir=repo) as pasta:
        subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        str(repo / 'scripts/criar-atalhos.ps1'), '-Destino', pasta],
                       check=True, capture_output=True)
        assert sorted(p.name for p in Path(pasta).iterdir()) == ['Hub iPad - Desligar.lnk', 'Hub iPad.lnk']
        for nome, bat in [('Hub iPad', 'Hub iPad.bat'), ('Hub iPad - Desligar', 'Hub iPad - Desligar.bat')]:
            resultado = subprocess.run(['powershell', '-NoProfile', '-Command',
                '$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:HUB_TEST_LINK); $s.TargetPath; $s.WorkingDirectory; $s.IconLocation'],
                env={**os.environ, 'HUB_TEST_LINK': str(Path(pasta) / (nome + '.lnk'))},
                check=True, capture_output=True, text=True)
            assert str(repo / bat) in resultado.stdout
            assert str(repo / 'assets/hub.ico') in resultado.stdout
