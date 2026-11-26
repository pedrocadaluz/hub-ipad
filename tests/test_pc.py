from hub.adapters.pc import coletar_pc


class FakePsutil:
    cpu_percent = staticmethod(lambda interval=None: 27.5)
    virtual_memory = staticmethod(lambda: type('Mem', (), {'percent': 61.0, 'used': 8 * 1024**3, 'total': 16 * 1024**3})())
    disk_usage = staticmethod(lambda path: type('Disk', (), {'percent': 48.0})())
    sensors_battery = staticmethod(lambda: None)
    net_io_counters = staticmethod(lambda: type('Net', (), {'bytes_recv': 100, 'bytes_sent': 50})())


def test_bateria_none_sem_bateria():
    value = coletar_pc(FakePsutil, amostra_anterior=None)
    assert value['bateria'] is None


def test_rede_primeira_amostra_zero():
    value = coletar_pc(FakePsutil, amostra_anterior=None)
    assert value['internet']['down_mbps'] == 0
    assert value['internet']['up_mbps'] == 0
    assert len(value['cpu']['historico']) == 60
