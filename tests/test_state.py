from datetime import datetime, timedelta, timezone

from hub.state import Bloco, Store


def test_store_marca_velho_apos_ttl():
    now = datetime.now(timezone.utc)
    store = Store(ttl_s=2, clock=lambda: now + timedelta(seconds=3))
    store.set('pc', Bloco('ok', now.isoformat(), {'cpu': 1}))
    assert store.snapshot()['pc']['estado'] == 'velho'
