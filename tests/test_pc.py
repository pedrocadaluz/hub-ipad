from hub.adapters.pc import coletar_pc, PCAdapter
from types import SimpleNamespace


class FakePsutil:
    cpu_times = staticmethod(lambda: SimpleNamespace(user=1, system=0, idle=3))
    cpu_count = staticmethod(lambda: 1)
    virtual_memory = staticmethod(lambda: type('Mem', (), {'percent': 61.0, 'used': 8 * 1024**3, 'total': 16 * 1024**3})())
    disk_usage = staticmethod(lambda path: type('Disk', (), {'percent': 48.0})())
    sensors_battery = staticmethod(lambda: None)
    net_io_counters = staticmethod(lambda pernic=True: {'eth0': type('Net', (), {'bytes_recv': 100, 'bytes_sent': 50})()})
    net_if_stats = staticmethod(lambda: {'eth0': SimpleNamespace(isup=True)})


def test_bateria_none_sem_bateria():
    value = coletar_pc(FakePsutil, amostra_anterior=None)
    assert value['bateria'] is None


def test_rede_primeira_amostra_zero():
    value = coletar_pc(FakePsutil, amostra_anterior=None)
    assert value['internet']['down_mbps'] == 0
    assert value['internet']['up_mbps'] == 0
    assert len(value['cpu']['historico']) == 60


def test_cpu_usa_deltas_independentes_da_thread():
    class Fake:
        def __init__(self): self.tick = 0
        def cpu_times(self):
            self.tick += 1
            return SimpleNamespace(user=self.tick * 1.0, system=0.0, idle=self.tick * 3.0)
        def cpu_count(self): return 1
        def virtual_memory(self): return SimpleNamespace(percent=50, used=1, total=2)
        def net_io_counters(self, pernic=True): return {'eth0': SimpleNamespace(bytes_recv=0, bytes_sent=0)}
        def net_if_stats(self): return {'eth0': SimpleNamespace(isup=True)}
        def disk_usage(self, path): return SimpleNamespace(percent=50)
        def sensors_battery(self): return None
    adapter = PCAdapter()
    adapter._psutil = Fake()
    times = iter([10.0, 11.0, 12.0])
    adapter._monotonic = lambda: next(times)
    import threading
    results = []
    for _ in range(3):
        thread = threading.Thread(target=lambda: results.append(adapter.coletar()['cpu']['pct']))
        thread.start(); thread.join()
    assert results == [0, 25, 25]


def test_rede_usa_interfaces_ativas_e_historico_de_60_amostras():
    class Fake:
        def __init__(self): self.received = 0
        def cpu_times(self): return SimpleNamespace(user=1, system=0, idle=3)
        def cpu_count(self): return 1
        def virtual_memory(self): return SimpleNamespace(percent=50, used=1, total=2)
        def net_if_stats(self): return {'eth0': SimpleNamespace(isup=True), 'vEthernet (Default)': SimpleNamespace(isup=True), 'eth1': SimpleNamespace(isup=False)}
        def net_io_counters(self, pernic=True):
            self.received += 1
            return {'eth0': SimpleNamespace(bytes_recv=self.received * 1_000_000, bytes_sent=self.received * 500_000),
                    'vEthernet (Default)': SimpleNamespace(bytes_recv=self.received * 9_000_000, bytes_sent=0),
                    'eth1': SimpleNamespace(bytes_recv=self.received * 9_000_000, bytes_sent=0)}
        def disk_usage(self, path): return SimpleNamespace(percent=50)
        def sensors_battery(self): return None
    adapter = PCAdapter()
    adapter._psutil = Fake()
    times = iter([20.0, 22.0, 24.0])
    adapter._monotonic = lambda: next(times)
    first = adapter.coletar()
    second = adapter.coletar()
    assert first['internet']['down_mbps'] == 0
    assert second['internet']['down_mbps'] == 4
    assert second['internet']['up_mbps'] == 2
    assert len(second['internet']['hist_down']) == 60
    assert len(second['internet']['hist_up']) == 60
