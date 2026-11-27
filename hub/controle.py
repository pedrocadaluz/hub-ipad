"""Controle local do processo do Hub, sem interface gráfica ou segredos."""

import json
import logging
from logging.handlers import RotatingFileHandler
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import uuid

import psutil


REPO = Path(__file__).resolve().parent.parent


def pasta_dados():
    return Path(os.environ.get('APPDATA') or Path.home() / 'AppData' / 'Roaming') / 'hub-ipad'


class Trava:
    """Arquivo persistente; a trava pertence ao descritor, não ao PID."""

    def __init__(self, pasta):
        self.pasta = Path(pasta)
        self.arquivo = None
        self.adquirida = False

    def __enter__(self):
        self.pasta.mkdir(parents=True, exist_ok=True)
        self.arquivo = (self.pasta / 'hub.lock').open('a+b')
        if self.arquivo.seek(0, 2) == 0:
            self.arquivo.write(b'0')
            self.arquivo.flush()
        self.arquivo.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(self.arquivo.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.arquivo, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.adquirida = True
        except OSError:
            self.arquivo.close()
            self.arquivo = None
        return self

    def __exit__(self, *_):
        if self.arquivo:
            self.arquivo.close()
        self.adquirida = False


def gravar_json(path, valor):
    temporario = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temporario.write_text(json.dumps(valor), encoding='utf-8')
        temporario.replace(path)
    finally:
        temporario.unlink(missing_ok=True)


def ler_pid(pasta):
    try:
        valor = json.loads((Path(pasta) / 'hub.pid').read_text(encoding='utf-8'))
        return valor if isinstance(valor, dict) else {}
    except (OSError, ValueError):
        return {}


def gravar_pid(pasta, processo=None):
    processo = processo or psutil.Process()
    registro = {'pid': processo.pid, 'created': processo.create_time(),
                'repo': str(REPO), 'instance': uuid.uuid4().hex}
    gravar_json(Path(pasta) / 'hub.pid', registro)
    return registro


def processo_validado(registro):
    try:
        pid = registro['pid']
        if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
            return None
        processo = psutil.Process(pid)
        comando = processo.cmdline()
        modulo = any(comando[i:i + 2] == ['-m', 'hub.servico'] for i in range(len(comando) - 1))
        if (processo.create_time() == registro['created'] and modulo
                and Path(processo.cwd()).resolve() == Path(registro['repo']).resolve()
                and Path(registro['repo']).resolve() == REPO
                and Path(processo.exe()).name.lower() in ('python.exe', 'pythonw.exe', 'python', 'python3', 'python3.13')):
            return processo
    except (psutil.Error, OSError, ValueError, KeyError, TypeError):
        pass
    return None


def limpar_estado(pasta, registro=None):
    pasta = Path(pasta)
    if registro is not None and ler_pid(pasta) != registro:
        return
    for nome in ('hub.pid', 'hub.porta'):
        (pasta / nome).unlink(missing_ok=True)


def estado(pasta):
    pasta = Path(pasta)
    registro = ler_pid(pasta)
    processo = processo_validado(registro)
    if processo is None:
        # Nunca apagar publicação parcial de um serviço que ainda segura a trava.
        with Trava(pasta) as trava:
            if trava.adquirida and processo_validado(ler_pid(pasta)) is None:
                limpar_estado(pasta)
        return None
    try:
        porta = int((pasta / 'hub.porta').read_text(encoding='ascii'))
        host = registro.get('host', '127.0.0.1')
        with socket.create_connection((host, porta), timeout=0.2):
            pass
        return {**registro, 'porta': porta}
    except (OSError, ValueError, OverflowError):
        return None


def ocioso(ultima_atividade, agora, minutos=0):
    return minutos > 0 and agora - ultima_atividade >= minutos * 60


def criar_log(pasta):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger('hub.servico.' + str(pasta.resolve()))
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = RotatingFileHandler(pasta / 'hub.log', maxBytes=1_000_000, backupCount=2, encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(message)s'))
        logger.addHandler(handler)
    return logger


def enviar_comando(pasta, registro, acao):
    if acao not in ('desligar', 'novo_qr'):
        raise ValueError('Comando inválido.')
    path = Path(pasta) / ('comando-' + registro['instance'] + '-' + uuid.uuid4().hex + '.json')
    gravar_json(path, {'acao': acao})


def ler_comandos(pasta, registro):
    acoes = []
    for path in Path(pasta).glob('comando-' + registro['instance'] + '-*.json'):
        try:
            acao = json.loads(path.read_text(encoding='utf-8')).get('acao')
            if acao in ('desligar', 'novo_qr'):
                acoes.append(acao)
        except (OSError, ValueError, AttributeError):
            pass
        finally:
            path.unlink(missing_ok=True)
    return acoes


def encerrar_processos(processos, prazo=5):
    """psutil protege terminate/kill contra reutilização de PID."""
    for processo in processos:
        try:
            processo.terminate()
        except psutil.NoSuchProcess:
            pass
    _, vivos = psutil.wait_procs(processos, timeout=prazo)
    for processo in vivos:
        try:
            processo.kill()
        except psutil.NoSuchProcess:
            pass
    _, restantes = psutil.wait_procs(vivos, timeout=2)
    if restantes:
        raise RuntimeError('Não foi possível encerrar todos os processos do Hub.')


def desligar(pasta, prazo=5):
    registro = ler_pid(pasta)
    processo = processo_validado(registro)
    if processo is None:
        estado(pasta)
        return False
    filhos = processo.children(recursive=True)
    enviar_comando(pasta, registro, 'desligar')
    try:
        processo.wait(timeout=prazo)
    except psutil.TimeoutExpired:
        # Só encerrar o pai se sua identidade ainda corresponder ao registro.
        atual = processo_validado(registro)
        if atual:
            filhos += atual.children(recursive=True)
            encerrar_processos(list({p.pid: p for p in filhos}.values()) + [atual], prazo=5)
    encerrar_processos(filhos, prazo=5)
    with Trava(pasta) as trava:
        if trava.adquirida:
            limpar_estado(pasta, registro)
    return True


def python_sem_console():
    executavel = Path(sys.executable)
    return executavel.with_name('pythonw.exe') if os.name == 'nt' else executavel


def iniciar(pasta, demo=False):
    atual = estado(pasta)
    if atual:
        return atual
    args = [str(python_sem_console()), '-m', 'hub.servico']
    if demo:
        args.append('--demo')
    subprocess.Popen(args, cwd=REPO, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, close_fds=True,
                     creationflags=(subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == 'nt' else 0,
                     start_new_session=os.name != 'nt')
    prazo = time.monotonic() + 20
    while time.monotonic() < prazo:
        atual = estado(pasta)
        if atual:
            return atual
        time.sleep(0.2)
    raise RuntimeError('O Hub não iniciou. Abra a pasta de dados e confira hub.log.')


def pasta_inicializar():
    return Path(os.environ['APPDATA']) / 'Microsoft/Windows/Start Menu/Programs/Startup'


def endereco_atual(pasta, atual, ip=None):
    if not atual:
        return None
    ip = atual.get('ip') or ip
    if not ip:
        return None
    try:
        sessao = json.loads((Path(pasta) / 'sessao.json').read_text(encoding='utf-8'))
        token = sessao.get('token')
        if isinstance(token, str) and token:
            from urllib.parse import quote
            return f"http://{ip}:{atual['porta']}/?t={quote(token, safe='')}"
    except (OSError, ValueError, AttributeError):
        pass
    return None


def inicializacao(ativar, destino=None):
    destino = Path(destino) if destino is not None else pasta_inicializar()
    atalho = destino / 'Hub iPad.lnk'
    if not ativar:
        atalho.unlink(missing_ok=True)
        return
    destino.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, 'HUB_LINK': str(atalho), 'HUB_PYTHONW': str(python_sem_console()), 'HUB_REPO': str(REPO)}
    subprocess.run(['powershell', '-NoProfile', '-NonInteractive', '-Command',
        "$ErrorActionPreference='Stop'; $s=(New-Object -ComObject WScript.Shell).CreateShortcut($env:HUB_LINK); "
        "$s.TargetPath=$env:HUB_PYTHONW; $s.Arguments='-m hub.servico'; $s.WorkingDirectory=$env:HUB_REPO; "
        "$s.IconLocation=(Join-Path $env:HUB_REPO 'assets/hub.ico'); $s.Save()"],
        env=env, capture_output=True, check=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
