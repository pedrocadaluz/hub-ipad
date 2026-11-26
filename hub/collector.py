from datetime import datetime, timezone
from threading import Event, Thread
import time

from .state import Bloco, Store


def _agora() -> str:
    return datetime.now(timezone.utc).isoformat()


class Collector:
    def __init__(self, adapters, store: Store):
        self.adapters = list(adapters)
        self.store = store
        self._stop = Event()
        self._client = Event()
        self._threads: list[Thread] = []
        self._started = False

    def definir_cliente_conectado(self, conectado: bool) -> None:
        if conectado:
            self._client.set()
        else:
            self._client.clear()

    def iniciar(self) -> None:
        if self._started:
            return
        self._started = True
        for adapter in self.adapters:
            thread = Thread(target=self._loop, args=(adapter,), name=f'hub-{adapter.id}', daemon=True)
            self._threads.append(thread)
            thread.start()

    def parar(self, timeout: float | None = None) -> None:
        self._stop.set()
        prazo = time.monotonic() + (timeout if timeout is not None else max((a.timeout_s for a in self.adapters), default=0) + 1)
        for thread in self._threads:
            thread.join(max(0, prazo - time.monotonic()))

    def _erro(self, adapter, mensagem, classe_excecao, inicio):
        diagnostico = getattr(adapter, '_diagnostico', None)
        if diagnostico:
            try:
                diagnostico.registrar_comando(adapter.id, 'coletar', None,
                    (time.monotonic() - inicio) * 1000, classe_excecao)
            except OSError:
                pass
        self.store.set(adapter.id, Bloco('erro', _agora(), {
            'mensagem': mensagem, 'status': 'erro', 'resumo': mensagem,
        }))

    def _loop(self, adapter) -> None:
        falhas = 0
        call_thread = None
        while not self._stop.is_set():
            if getattr(adapter, 'remoto', False) and not self._client.is_set():
                self._stop.wait(0.25)
                continue
            if call_thread is not None and call_thread.is_alive():
                self._stop.wait(adapter.intervalo_s)
                continue
            inicio = time.monotonic()
            result: list = []
            done = Event()

            def run():
                try:
                    result.append((True, adapter.coletar()))
                except Exception as error:
                    result.append((False, type(error).__name__))
                finally:
                    done.set()

            call_thread = Thread(target=run, name=f'hub-call-{adapter.id}', daemon=True)
            call_thread.start()
            if not done.wait(getattr(adapter, 'timeout_coleta_s', adapter.timeout_s)):
                self._erro(adapter, 'Tempo limite excedido na coleta', 'TimeoutError', inicio)
                falhas += 1
            elif not result[0][0]:
                self._erro(adapter, 'Falha na coleta', result[0][1], inicio)
                falhas += 1
            else:
                value = result[0][1]
                state = value.get('estado', 'ok') if isinstance(value, dict) else 'ok'
                if isinstance(value, dict) and set(value) == {'estado', 'valor'}:
                    payload = value['valor']
                elif isinstance(value, dict) and 'estado' in value:
                    payload = {key: item for key, item in value.items() if key != 'estado'}
                else:
                    payload = value
                self.store.set(adapter.id, Bloco(state, _agora(), payload, ttl_s=adapter.intervalo_s * 2.5))
                falhas = 0
            intervalo = adapter.intervalo_s * (min(8, 2 ** (falhas - 1)) if falhas else 1)
            self._stop.wait(max(0, intervalo - (time.monotonic() - inicio)))
