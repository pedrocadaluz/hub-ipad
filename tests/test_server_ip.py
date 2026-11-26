from hub.server import ip_privado


def test_ip_publico_recusado():
    assert ip_privado('8.8.8.8') is False
    assert ip_privado('192.168.1.10') is True
