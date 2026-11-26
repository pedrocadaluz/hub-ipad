from datetime import datetime, timedelta
import socket

from hub.launcher import descobrir_ip_privado, porta_livre, deve_desligar_por_ociosidade


def test_descobre_ip_privado():
    assert descobrir_ip_privado() is not None


def test_porta_ocupada_escolhe_proxima():
    sock = socket.socket()
    sock.bind(('0.0.0.0', 0))
    occupied = sock.getsockname()[1]
    assert porta_livre(occupied) != occupied
    sock.close()


def test_ocioso_30min_desliga():
    last = datetime(2026, 1, 1, 10, 0, 0)
    assert deve_desligar_por_ociosidade(last, last + timedelta(minutes=29, seconds=59)) is False
    assert deve_desligar_por_ociosidade(last, last + timedelta(minutes=30)) is True

