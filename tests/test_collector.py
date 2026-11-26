import time

from hub.collector import Collector
from hub.state import Store


class SampleAdapter:
    def __init__(self, id, callback, intervalo_s=0.02, timeout_s=0.2, remoto=False):
        self.id = id
        self.callback = callback
        self.intervalo_s = intervalo_s
        self.timeout_s = timeout_s
        self.remoto = remoto

    def coletar(self):
        return self.callback()


def wait_until(fn):
    limit = time.monotonic() + 1
    while time.monotonic() < limit:
        if fn():
            return True
        time.sleep(0.01)
    return False


def test_falha_de_um_adaptador_nao_derruba_outro():
    store = Store()
    collector = Collector([
        SampleAdapter('falha', lambda: (_ for _ in ()).throw(ValueError('no'))),
        SampleAdapter('bom', lambda: {'v': 1}),
    ], store)
    collector.iniciar()
    assert wait_until(lambda: store.get('bom') is not None)
    collector.parar()
    assert store.get('bom').valor == {'v': 1}
    assert store.get('falha').estado == 'erro'


def test_excecao_de_adaptador_de_cota_fica_isolada_dos_demais():
    store = Store()
    broken_quota = SampleAdapter('codex_quota', lambda: (_ for _ in ()).throw(AttributeError('limite invalido')))
    healthy_quota = SampleAdapter('claude_quota', lambda: {'estado': 'ok', 'valor': {'provedores': [{'id': 'claude'}]}})
    collector = Collector([broken_quota, healthy_quota], store)

    collector.iniciar()
    assert wait_until(lambda: store.get('codex_quota') is not None and store.get('claude_quota') is not None)
    collector.parar()

    assert store.get('codex_quota').estado == 'erro'
    assert store.get('claude_quota').estado == 'ok'


def test_timeout_marca_erro():
    store = Store()
    collector = Collector([SampleAdapter('lento', lambda: time.sleep(0.2), timeout_s=0.02)], store)
    collector.iniciar()
    assert wait_until(lambda: store.get('lento') is not None)
    collector.parar()
    assert store.get('lento').estado == 'erro'


def test_coletor_remoto_so_roda_com_cliente_conectado():
    calls = []
    adapter = SampleAdapter('remote', lambda: calls.append(True) or {})
    adapter.remoto = True
    collector = Collector([adapter], Store())
    collector.iniciar()
    time.sleep(0.06)
    assert calls == []
    collector.definir_cliente_conectado(True)
    assert wait_until(lambda: bool(calls))
    collector.parar()


def test_timeout_nao_cria_threads_de_coleta_acumuladas():
    started = __import__('threading').Event()
    release = __import__('threading').Event()
    adapter = SampleAdapter('travado', lambda: (started.set(), release.wait(1)), intervalo_s=0.01, timeout_s=0.02)
    collector = Collector([adapter], Store())
    collector.iniciar()
    assert started.wait(1)
    time.sleep(0.08)
    calls = [thread for thread in __import__('threading').enumerate() if thread.name == 'hub-call-travado']
    assert len(calls) == 1
    release.set()
    collector.parar()


def test_coletor_separa_estado_do_payload_de_todos_adaptadores():
    store = Store()
    adapter = SampleAdapter('envelopado', lambda: {'estado': 'sem_dados', 'valor': {'itens': []}})
    collector = Collector([adapter], store)
    collector.iniciar()
    assert wait_until(lambda: store.get('envelopado') is not None)
    collector.parar()
    block = store.get('envelopado')
    assert block.estado == 'sem_dados'
    assert block.valor == {'itens': []}


def test_coletor_remove_estado_embutido_em_payload_legado():
    store = Store()
    adapter = SampleAdapter('legado', lambda: {'estado': 'ok', 'status': 'aviso', 'resumo': 'fixture'})
    collector = Collector([adapter], store)
    collector.iniciar()
    assert wait_until(lambda: store.get('legado') is not None)
    collector.parar()
    assert store.get('legado').estado == 'ok'
    assert store.get('legado').valor == {'status': 'aviso', 'resumo': 'fixture'}
