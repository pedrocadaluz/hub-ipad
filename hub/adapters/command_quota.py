from threading import Lock, Thread
import shutil
import subprocess
import time
from datetime import datetime, timezone

from .base import Adapter
from .diagnostics import DiagnosticLogger


class CommandFailure(Exception):
    def __init__(self, etapa, classe_excecao=None, codigo_retorno=None):
        super().__init__(classe_excecao or 'Falha no comando')
        self.etapa = etapa
        self.classe_excecao = classe_excecao
        self.codigo_retorno = codigo_retorno


class ComandoQuotaAdapter(Adapter):
    """Atualiza em segundo plano e nunca espera o subprocesso no coletor."""
    def __init__(self, id, intervalo_s, timeout_s, comando, parser, initial_delay_s=0):
        super().__init__(id, 5, timeout_s)
        self.refresh_intervalo_s = intervalo_s
        self.comando = comando
        self.parser = parser
        self.initial_delay_s = initial_delay_s
        self._clock = time.monotonic
        self._updated_at = None
        self._attempted_at = None
        self._started_at = None
        self._result = None
        self._lock = Lock()
        self._worker = None
        self._diagnostico = None

    def habilitar_diagnostico(self, path):
        self._diagnostico = DiagnosticLogger(path)

    def _registrar_falha(self, error, iniciado):
        if self._diagnostico is None:
            return
        try:
            self._diagnostico.registrar_comando(
                self.id,
                getattr(error, 'etapa', 'executar_comando'),
                getattr(error, 'codigo_retorno', None),
                (time.perf_counter() - iniciado) * 1000,
                getattr(error, 'classe_excecao', None) or type(error).__name__,
            )
        except OSError:
            pass

    def _obter_resposta(self):
        stage = 'resolver_executavel'
        process = None
        try:
            executable = shutil.which(self.comando[0])
            if executable is None:
                raise FileNotFoundError
            stage = 'iniciar_processo'
            process = subprocess.Popen([executable, *self.comando[1:]], stdin=subprocess.PIPE,
                                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                       text=True, encoding='utf-8', errors='replace',
                                       shell=False, bufsize=1, env=self.env())
            stage = 'ler_resposta'
            try:
                stdout, _ = process.communicate(self.stdin(), timeout=self.timeout_s)
            except subprocess.TimeoutExpired as timeout:
                partial = timeout.output or ''
                if isinstance(partial, bytes):
                    partial = partial.decode('utf-8', errors='replace')
                if self.parser(partial):
                    return partial
                raise timeout
            if process.returncode:
                raise CommandFailure(stage, codigo_retorno=process.returncode)
            return stdout
        except CommandFailure:
            raise
        except Exception as error:
            raise CommandFailure(stage, classe_excecao=type(error).__name__) from None
        finally:
            if process is not None and process.poll() is None:
                try:
                    process.kill()
                except OSError:
                    pass
                try:
                    process.wait(timeout=1)
                except (OSError, subprocess.SubprocessError):
                    pass

    def stdin(self):
        return None

    def env(self):
        return None

    def _executar(self):
        iniciado = time.perf_counter()
        try:
            stdout = self._obter_resposta()
            result = self.parser(stdout)
            if not result:
                raise CommandFailure('analisar_resposta', classe_excecao='RespostaInvalida')
            with self._lock:
                self._result = result
                self._updated_at = self._clock()
        except Exception as error:
            self._registrar_falha(error, iniciado)
        finally:
            with self._lock:
                self._worker = None

    def _refresh(self):
        now = self._clock()
        with self._lock:
            if self._worker and self._worker.is_alive():
                return
            if self._started_at is None:
                self._started_at = now
                if self.initial_delay_s:
                    return
            if now - self._started_at < self.initial_delay_s:
                return
            if self._attempted_at is not None and now - self._attempted_at < self.refresh_intervalo_s:
                return
            self._attempted_at = now
            self._worker = Thread(target=self._executar, name=f'hub-cota-{self.id}', daemon=True)
            self._worker.start()

    def consultar(self):
        self._refresh()
        with self._lock:
            return self._result

    def coletar(self):
        result = self.consultar()
        if result is None:
            return {'estado': 'sem_dados', 'valor': self.valor_vazio()}
        return {'estado': 'ok', 'valor': result}

    def valor_vazio(self):
        return {}


def reset_expirado(value, now=None):
    if not isinstance(value, str):
        return False
    try:
        reset = datetime.fromisoformat(value.replace('Z', '+00:00'))
        if reset.tzinfo is None:
            reset = reset.replace(tzinfo=timezone.utc)
        return reset <= (now or datetime.now(timezone.utc))
    except (TypeError, ValueError, OverflowError):
        return False
