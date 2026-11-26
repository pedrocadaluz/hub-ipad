from collections import deque
import os
import time

from .base import Adapter


_VIRTUAL_INTERFACE_MARKERS = (
    'loopback', 'vethernet', 'isatap', 'teredo', 'vmware', 'virtualbox', 'docker', 'wsl',
)


class PCAdapter(Adapter):
    def __init__(self, intervalo_s: float = 2):
        super().__init__('pc', intervalo_s, timeout_s=2)
        self._cpu_history = deque(maxlen=60)
        self._down_history = deque(maxlen=60)
        self._up_history = deque(maxlen=60)
        self._previous_cpu = None
        self._previous_net = None
        self._previous_time = None
        self._psutil = None
        self._monotonic = time.monotonic

    def coletar(self) -> dict:
        if self._psutil is None:
            import psutil
            self._psutil = psutil
        now = self._monotonic()
        value = coletar_pc(self._psutil, self._previous_cpu, self._previous_net,
                           self._previous_time, self._cpu_history, self._down_history,
                           self._up_history, now)
        self._previous_cpu = self._psutil.cpu_times()
        self._previous_net = _contadores_rede(self._psutil)
        self._previous_time = now
        return value


def _total_cpu(times):
    return sum(getattr(times, name, 0.0) for name in ('user', 'system', 'nice', 'iowait', 'irq', 'softirq', 'steal', 'interrupt', 'dpc')) + getattr(times, 'idle', 0.0)


def _ocupado_cpu(times):
    return _total_cpu(times) - getattr(times, 'idle', 0.0) - getattr(times, 'iowait', 0.0)


def _contadores_rede(psutil_module):
    interfaces = psutil_module.net_io_counters(pernic=True) or {}
    try:
        stats = psutil_module.net_if_stats()
    except (AttributeError, OSError):
        stats = {}
    recv = sent = 0
    for name, counters in interfaces.items():
        if not isinstance(name, str):
            continue
        lowered = name.casefold()
        if any(marker in lowered for marker in _VIRTUAL_INTERFACE_MARKERS):
            continue
        status = stats.get(name)
        if not getattr(status, 'isup', False):
            continue
        if not all(isinstance(getattr(counters, field, None), (int, float)) for field in ('bytes_recv', 'bytes_sent')):
            continue
        recv += counters.bytes_recv
        sent += counters.bytes_sent
    return recv, sent


def _fill_history(history, value):
    history.append(value)
    if len(history) == 1:
        history.extend([value] * 59)


def coletar_pc(psutil_module, cpu_anterior=None, rede_anterior=None, tempo_anterior=None,
               historico=None, hist_down=None, hist_up=None, agora=None, amostra_anterior=None):
    if amostra_anterior is not None and rede_anterior is None:
        rede_anterior = (amostra_anterior.bytes_recv, amostra_anterior.bytes_sent)
        tempo_anterior = time.monotonic() - 2
    history = historico if historico is not None else deque(maxlen=60)
    down_history = hist_down if hist_down is not None else deque(maxlen=60)
    up_history = hist_up if hist_up is not None else deque(maxlen=60)
    now = time.monotonic() if agora is None else agora
    cpu_times = psutil_module.cpu_times()
    cpu = 0
    if cpu_anterior is not None:
        total_delta = _total_cpu(cpu_times) - _total_cpu(cpu_anterior)
        busy_delta = _ocupado_cpu(cpu_times) - _ocupado_cpu(cpu_anterior)
        if total_delta > 0:
            cpu = round(max(0, min(100, busy_delta / total_delta * 100)))
    _fill_history(history, cpu)
    memory = psutil_module.virtual_memory()
    net = _contadores_rede(psutil_module)
    elapsed = max(0.0, now - tempo_anterior) if tempo_anterior is not None else 0.0
    if rede_anterior is None or elapsed <= 0:
        down = up = 0.0
    else:
        down = max(0, net[0] - rede_anterior[0]) * 8 / elapsed / 1_000_000
        up = max(0, net[1] - rede_anterior[1]) * 8 / elapsed / 1_000_000
    down, up = round(down, 1), round(up, 1)
    _fill_history(down_history, down)
    _fill_history(up_history, up)
    disk = psutil_module.disk_usage(os.environ.get('SystemDrive', 'C:') + os.sep)
    battery_info = psutil_module.sensors_battery()
    battery = None if battery_info is None else {
        'pct': round(battery_info.percent), 'carregando': bool(battery_info.power_plugged)
    }
    return {
        'cpu': {'pct': cpu, 'historico': list(history)},
        'memoria': {'pct': round(memory.percent), 'usada_gb': round(memory.used / 1024**3, 1), 'total_gb': round(memory.total / 1024**3, 1)},
        'internet': {'down_mbps': down, 'up_mbps': up, 'hist_down': list(down_history), 'hist_up': list(up_history)},
        'disco': {'pct': round(disk.percent)},
        'bateria': battery,
    }
