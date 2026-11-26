from threading import Lock, Thread
import subprocess
import time

from .base import Adapter


class ComandoQuotaAdapter(Adapter):
    """Atualiza em segundo plano e nunca espera o subprocesso no coletor."""
    def __init__(self, id, intervalo_s, timeout_s, comando, parser, initial_delay_s=0):
        super().__init__(id, intervalo_s, timeout_s)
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

    def _executar(self):
        process = None
        try:
            process = subprocess.Popen(self.comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.DEVNULL, text=True, encoding='utf-8',
                                       errors='replace', shell=False)
            try:
                stdout, _ = process.communicate(self.stdin(), timeout=self.timeout_s)
            except subprocess.TimeoutExpired as timeout:
                partial = timeout.output or ''
                if isinstance(partial, bytes):
                    partial = partial.decode('utf-8', errors='replace')
                result = self.parser(partial)
                if result:
                    process.kill()
                    try:
                        process.communicate(timeout=1)
                    except subprocess.SubprocessError:
                        pass
                    with self._lock:
                        self._result = result
                        self._updated_at = self._clock()
                    return
                raise
            if process.returncode != 0:
                raise RuntimeError('quota command failed')
            result = self.parser(stdout)
            if not result:
                raise ValueError('empty quota response')
            with self._lock:
                self._result = result
                self._updated_at = self._clock()
        except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError, RuntimeError):
            if process is not None and process.poll() is None:
                process.kill()
                try:
                    process.communicate(timeout=1)
                except subprocess.SubprocessError:
                    pass
        finally:
            with self._lock:
                self._worker = None

    def stdin(self):
        return None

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
            if self._attempted_at is not None and now - self._attempted_at < self.intervalo_s:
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
