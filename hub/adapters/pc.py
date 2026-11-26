from collections import deque
import os

from .base import Adapter


class PCAdapter(Adapter):
    def __init__(self, intervalo_s: float = 2):
        super().__init__('pc', intervalo_s, timeout_s=2)
        self._history = deque(maxlen=60)
        self._previous_net = None
        self._psutil = None

    def coletar(self) -> dict:
        if self._psutil is None:
            import psutil
            self._psutil = psutil
        value = coletar_pc(self._psutil, self._previous_net, self._history)
        self._previous_net = self._psutil.net_io_counters()
        return value


def coletar_pc(psutil_module, amostra_anterior=None, historico=None):
    history = historico if historico is not None else deque(maxlen=60)
    cpu = round(psutil_module.cpu_percent(interval=None))
    history.append(cpu)
    if len(history) == 1:
        history.extend([cpu] * 59)
    memory = psutil_module.virtual_memory()
    net = psutil_module.net_io_counters()
    if amostra_anterior is None:
        down = up = 0.0
    else:
        down = max(0, net.bytes_recv - amostra_anterior.bytes_recv) * 8 / 2_000_000
        up = max(0, net.bytes_sent - amostra_anterior.bytes_sent) * 8 / 2_000_000
    disk = psutil_module.disk_usage(os.environ.get('SystemDrive', 'C:') + os.sep)
    battery_info = psutil_module.sensors_battery()
    battery = None if battery_info is None else {
        'pct': round(battery_info.percent), 'carregando': bool(battery_info.power_plugged)
    }
    return {
        'cpu': {'pct': cpu, 'historico': list(history)},
        'memoria': {'pct': round(memory.percent), 'usada_gb': round(memory.used / 1024**3, 1), 'total_gb': round(memory.total / 1024**3, 1)},
        'internet': {'down_mbps': round(down, 1), 'up_mbps': round(up, 1), 'hist_down': [], 'hist_up': []},
        'disco': {'pct': round(disk.percent)},
        'bateria': battery,
    }
