import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from types import SimpleNamespace

import psutil
import pytest

from hub import controle


def test_trava_exclusiva_liberada_ao_fechar(tmp_path):
    with controle.Trava(tmp_path) as primeira:
        assert primeira.adquirida
        with controle.Trava(tmp_path) as segunda:
            assert not segunda.adquirida
    with controle.Trava(tmp_path) as terceira:
        assert terceira.adquirida


def test_pid_alheio_nao_e_vivo_e_nunca_e_encerrado(tmp_path):
    processo = psutil.Process()
    controle.gravar_pid(tmp_path, processo)
    (tmp_path / 'hub.porta').write_text('8787')
    assert controle.estado(tmp_path) is None
    assert controle.desligar(tmp_path) is False
    assert processo.is_running()
    assert not (tmp_path / 'hub.pid').exists()


def test_pid_reciclado_ou_comando_diferente_nao_e_aceito(tmp_path):
    registro = {'pid': os.getpid(), 'created': 1, 'repo': str(Path.cwd()), 'instance': 'teste'}
    (tmp_path / 'hub.pid').write_text(json.dumps(registro))
    assert controle.processo_validado(registro) is None
    registro['created'] = psutil.Process().create_time()
    assert controle.processo_validado(registro) is None


@pytest.mark.parametrize('host', ['127.0.0.1', '127.0.0.2'])
def test_estado_exige_identidade_e_tcp_sem_apagar_servico_vivo(monkeypatch, tmp_path, host):
    registro = {'pid': 123, 'created': 100, 'repo': str(controle.REPO), 'instance': 'teste', 'host': host}
    processo = SimpleNamespace(create_time=lambda: 100,
        cmdline=lambda: ['pythonw.exe', '-m', 'hub.servico'],
        cwd=lambda: str(controle.REPO), exe=lambda: 'C:/Python/pythonw.exe')
    monkeypatch.setattr(psutil, 'Process', lambda pid: processo)
    controle.gravar_json(tmp_path / 'hub.pid', registro)
    with socket.socket() as listener:
        listener.bind((host, 0))
        listener.listen()
        porta = listener.getsockname()[1]
        (tmp_path / 'hub.porta').write_text(str(porta))
        assert controle.estado(tmp_path) == {**registro, 'porta': porta}
        processo.cwd = lambda: str(controle.REPO.parent)
        assert controle.processo_validado(registro) is None
        processo.cwd = lambda: str(controle.REPO)
    assert controle.estado(tmp_path) is None
    assert (tmp_path / 'hub.pid').exists()


def test_trava_impede_outro_interpretador(tmp_path):
    with controle.Trava(tmp_path):
        resultado = subprocess.run([sys.executable, '-c',
            'from hub.controle import Trava; import sys; '
            't=Trava(sys.argv[1]); t.__enter__(); sys.exit(1 if t.adquirida else 0)', str(tmp_path)],
            capture_output=True)
        assert resultado.returncode == 0


def test_estado_nao_apaga_pid_enquanto_servico_inicia(tmp_path):
    with controle.Trava(tmp_path):
        (tmp_path / 'hub.pid').write_text('{')
        assert controle.estado(tmp_path) is None
        assert (tmp_path / 'hub.pid').exists()


@pytest.mark.parametrize('minutos,agora,esperado', [(0, 999999, False), (1, 59, False), (1, 60, True)])
def test_inatividade_zero_nunca_desliga(minutos, agora, esperado):
    assert controle.ocioso(0, agora, minutos) is esperado


def test_log_rotaciona_sem_crescer_indefinidamente(tmp_path):
    logger = controle.criar_log(tmp_path)
    try:
        for _ in range(14000):
            logger.info('Evento de teste ' + 'x' * 90)
        for handler in logger.handlers:
            handler.flush()
        assert (tmp_path / 'hub.log.1').exists()
        assert (tmp_path / 'hub.log').stat().st_size <= 1_000_000
        assert len(list(tmp_path.glob('hub.log*'))) <= 3
    finally:
        for handler in logger.handlers[:]:
            handler.close()
            logger.removeHandler(handler)


def test_comandos_sao_vinculados_a_instancia(tmp_path):
    registro = {'instance': 'instancia-a'}
    controle.enviar_comando(tmp_path, registro, 'novo_qr')
    assert controle.ler_comandos(tmp_path, {'instance': 'instancia-b'}) == []
    assert controle.ler_comandos(tmp_path, registro) == ['novo_qr']
    assert controle.ler_comandos(tmp_path, registro) == []


def test_desligar_encerra_arvore_criada_pelo_teste(monkeypatch, tmp_path):
    programa = ('import subprocess, sys, time; '
                'p=subprocess.Popen([sys.executable,"-c","import time; time.sleep(60)"]); '
                'print(p.pid, flush=True); time.sleep(60)')
    pai = subprocess.Popen([sys.executable, '-c', programa], stdout=subprocess.PIPE, text=True)
    filho = psutil.Process(int(pai.stdout.readline()))
    processo = psutil.Process(pai.pid)
    try:
        registro = controle.gravar_pid(tmp_path, processo)
        # Este helper não é hub.servico; liberar só esta identidade controlada.
        monkeypatch.setattr(controle, 'processo_validado', lambda r: processo if r == registro and processo.is_running() else None)
        assert controle.desligar(tmp_path, prazo=0.05)
        assert not filho.is_running()
        assert not processo.is_running()
        assert not (tmp_path / 'hub.pid').exists()
    finally:
        for p in (filho, processo):
            if p.is_running():
                p.kill()
                p.wait(timeout=5)
        pai.stdout.close()
        pai.wait(timeout=5)


def test_processos_resistentes_recebem_kill_depois_do_prazo(monkeypatch):
    eventos = []
    class Resistente:
        def terminate(self):
            eventos.append('terminate')
        def kill(self):
            eventos.append('kill')
    processo = Resistente()
    def esperar(processos, timeout):
        eventos.append(timeout)
        return ([], processos) if len(eventos) == 2 else (processos, [])
    monkeypatch.setattr(psutil, 'wait_procs', esperar)
    controle.encerrar_processos([processo])
    assert eventos == ['terminate', 5, 'kill', 2]


@pytest.mark.skipif(os.name != 'nt', reason='atalho do Windows')
def test_atalho_inicializacao_criado_e_removido_em_pasta_do_repo():
    import tempfile
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as pasta:
        destino = Path(pasta)
        controle.inicializacao(True, destino)
        atalho = destino / 'Hub iPad.lnk'
        assert atalho.exists()
        resultado = subprocess.run(['powershell', '-NoProfile', '-Command',
            "$s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:HUB_TEST_LINK); $s.TargetPath; $s.Arguments; $s.WorkingDirectory"],
            env={**os.environ, 'HUB_TEST_LINK': str(atalho)}, capture_output=True, text=True, check=True)
        assert 'pythonw.exe' in resultado.stdout.lower()
        assert '-m hub.servico' in resultado.stdout
        assert str(Path.cwd()) in resultado.stdout
        controle.inicializacao(False, destino)
        assert not atalho.exists()
