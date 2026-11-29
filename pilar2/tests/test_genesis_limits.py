"""Devolución 29/11: el génesis no financia premios ni llena bloques sin límite."""
import asyncio
import json
from unittest.mock import AsyncMock

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from httpx import ASGITransport, AsyncClient

from coordinator import accounts, blocks, ledger
from coordinator import main as api
from tpi_common import firmas, keys


def transaction(**extra):
    return {"sender": "user-1", "receiver": "user-2", "amount": 1, **extra}


def client(ip="192.0.2.1", headers=None):
    return AsyncClient(transport=ASGITransport(app=api.app, client=(ip, 1234)),
                       base_url="http://test", headers=headers)


async def prepare(r, monkeypatch, limit=3):
    monkeypatch.setattr(api, "GENESIS_TX_PER_IP_MINUTE", limit, raising=False)
    monkeypatch.setattr(api, "GENESIS_TRUST_PROXY_HEADERS", False, raising=False)
    monkeypatch.setattr(api, "state", {"r": r, "reserve": r.register_script(ledger.RESERVE_LUA)})
    await r.set(keys.balance("user-1"), 100_000)


@pytest.mark.parametrize("path,receiver", [
    ("/transactions", "user-2"), ("/transactions/bulk", "user-1")])
def test_genesis_reserva_solo_monto_y_no_acepta_fee_del_cliente(redis_db, monkeypatch, path, receiver):
    async def go():
        async with redis_db() as r:
            await prepare(r, monkeypatch)
            await r.set(keys.balance("user-1"), 100)  # alcanza exactamente para el monto
            tx = transaction(receiver=receiver, fee=999)
            async with client() as http:
                response = await http.post(path, json=[tx] if path.endswith("bulk") else tx)
            assert response.status_code == 202
            pending = [json.loads(t) for t in await r.lrange(keys.TX_PENDING, 0, -1)]
            assert len(pending) == 1 and pending[0]["fee"] == 0
            assert int(await r.get(keys.pending_out("user-1"))) == 100
    asyncio.run(go())


def test_mil_transacciones_genesis_no_agregan_comisiones_al_premio(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r:
            await prepare(r, monkeypatch, limit=1000)
            async with client() as http:
                response = await http.post("/transactions/bulk", json=[transaction()] * 1000)
            assert response.json()["accepted"] == 1000
            pending = await r.lrange(keys.TX_PENDING, 0, -1)
            await r.rename(keys.TX_PENDING, keys.tx_inflight(1))
            cur = {"block_id": "1-a", "index": 1, "previous_hash": "0" * 32,
                   "tx_digest": "d" * 64, "prefix": "00", "created": 1.0}
            await r.set(keys.CHAIN_TIP, cur["previous_hash"])
            await r.set(keys.MINING_CURRENT, json.dumps(cur))
            chain = blocks.Chain(r, None, None, api.logger)
            monkeypatch.setattr(chain, "flush_outbox", AsyncMock(return_value=0))
            assert await chain._seal_block(cur, {"hash": "00" + "a" * 30, "worker": "minero"}, 1) == "sealed"
            block = json.loads(await r.get(keys.block(1)))
            assert len(pending) == 1000 and block["fees_cents"] == 0
            assert block["reward_cents"] == block["subsidy_cents"]
            assert int(await r.get(keys.balance("user-1"))) == 0
            assert int(await r.get(keys.balance("user-2"))) == 100_000
            assert int(await r.get(keys.pending_out("user-1"))) == 0
    asyncio.run(go())


def test_limite_compartido_entre_ruta_individual_bulk_y_cuentas(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r:
            await prepare(r, monkeypatch)
            await r.set(keys.balance("user-3"), 10000)
            async with client() as http:
                assert (await http.post("/transactions", json=transaction())).status_code == 202
                bulk = await http.post("/transactions/bulk", json=[transaction(sender="user-3")] * 4)
                assert bulk.status_code == 202
                assert (bulk.json()["accepted"], bulk.json()["rejected"]) == (2, 2)
                assert bulk.json()["results"][2]["code"] == "genesis_rate_limit"
                # Una firma inventada no convierte una cuenta del génesis en una cuenta firmada.
                limited = await http.post("/transactions", json=transaction(signature="falsa"))
                assert limited.status_code == 429 and limited.headers["retry-after"] == "60"
                all_limited = await http.post("/transactions/bulk", json=[transaction()] * 2)
                assert all_limited.status_code == 429 and all_limited.json()["accepted"] == 0
            assert await r.llen(keys.TX_PENDING) == 3
            assert int(await r.get(keys.pending_out("user-1"))) == 100
            assert int(await r.get(keys.pending_out("user-3"))) == 200
    asyncio.run(go())


def test_limite_por_ip_independiente_y_compartido_entre_replicas(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r, redis_db() as replica:
            await prepare(r, monkeypatch, limit=2)
            async with client() as one, client("192.0.2.2") as two:
                assert (await one.post("/transactions", json=transaction())).status_code == 202
                # Otra conexión Redis representa otra réplica del coordinator.
                monkeypatch.setitem(api.state, "r", replica)
                monkeypatch.setitem(api.state, "reserve", replica.register_script(ledger.RESERVE_LUA))
                assert (await one.post("/transactions", json=transaction())).status_code == 202
                assert (await one.post("/transactions", json=transaction())).status_code == 429
                assert (await two.post("/transactions", json=transaction())).status_code == 202
    asyncio.run(go())


def test_limite_atomico_ante_pedidos_concurrentes(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r:
            await prepare(r, monkeypatch, limit=5)
            async with client() as http:
                responses = await asyncio.gather(*(http.post("/transactions", json=transaction()) for _ in range(30)))
            assert [v.status_code for v in responses].count(202) == 5
            assert [v.status_code for v in responses].count(429) == 25
            assert await r.llen(keys.TX_PENDING) == 5
            assert int(await r.get(keys.pending_out("user-1"))) == 500
    asyncio.run(go())


def test_ventana_expira_y_rechazos_no_la_extienden(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r:
            await prepare(r, monkeypatch, limit=1)
            async with client() as http:
                assert (await http.post("/transactions", json=transaction())).status_code == 202
                counters = [key async for key in r.scan_iter("ratelimit:genesis:*")]
                assert len(counters) == 1 and 0 < await r.ttl(counters[0]) <= 60
                await r.pexpire(counters[0], 300)
                assert (await http.post("/transactions", json=transaction())).status_code == 429
                assert 0 < await r.pttl(counters[0]) <= 300
                for _ in range(50):
                    if not await r.exists(counters[0]):
                        break
                    await asyncio.sleep(.02)
                assert not await r.exists(counters[0])
                assert (await http.post("/transactions", json=transaction())).status_code == 202
    asyncio.run(go())


def test_firmadas_conservan_comision_y_no_consumen_cupo_genesis(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r:
            await prepare(r, monkeypatch, limit=1)
            private = Ed25519PrivateKey.generate()
            await r.set(keys.account_pubkey("ana"), private.public_key().public_bytes_raw().hex())
            await r.set(keys.balance("ana"), 10000)
            async with client() as http:
                for seq in (1, 2):
                    msg = accounts.tx_message("ana", "user-2", 100, seq)
                    signed = transaction(sender="ana", seq=seq, fee=0,
                                         signature=private.sign(firmas.domain(msg)).hex())
                    assert (await http.post("/transactions", json=signed)).status_code == 202
                assert (await http.post("/transactions", json=transaction())).status_code == 202
                assert (await http.post("/transactions", json=transaction())).status_code == 429
                msg = accounts.tx_message("ana", "user-2", 100, 3)
                signed = transaction(sender="ana", seq=3, signature=private.sign(firmas.domain(msg)).hex())
                bulk = await http.post("/transactions/bulk", json=[transaction(), signed])
                assert (bulk.json()["accepted"], bulk.json()["rejected"]) == (1, 1)
            pending = [json.loads(t) for t in await r.lrange(keys.TX_PENDING, 0, -1)]
            assert [t["fee"] for t in pending] == [ledger.TX_FEE_CENTS] * 2 + [0, ledger.TX_FEE_CENTS]
            assert int(await r.get(keys.pending_out("ana"))) == 300 + 3 * ledger.TX_FEE_CENTS
    asyncio.run(go())


def test_headers_falsos_no_cambian_ip_en_acceso_directo(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r:
            await prepare(r, monkeypatch, limit=1)
            async with client() as http:
                for i, expected in ((1, 202), (2, 429)):
                    response = await http.post("/transactions", json=transaction(), headers={
                        "CF-Connecting-IP": f"198.51.100.{i}", "X-Forwarded-For": f"198.51.100.{i}"})
                    assert response.status_code == expected
    asyncio.run(go())


def test_proxy_habilitado_distingue_ips_cloudflare(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r:
            await prepare(r, monkeypatch, limit=1)
            monkeypatch.setattr(api, "GENESIS_TRUST_PROXY_HEADERS", True)
            async with client("10.70.0.10") as http:
                for ip, expected in (("198.51.100.1", 202), ("198.51.100.2", 202), ("198.51.100.1", 429)):
                    response = await http.post("/transactions", json=transaction(), headers={"CF-Connecting-IP": ip})
                    assert response.status_code == expected
    asyncio.run(go())
