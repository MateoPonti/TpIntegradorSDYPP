"""Devolución punto 3: un token compartido no permite operar con una identidad ajena."""
import asyncio
import time
from unittest.mock import AsyncMock

import pytest
from httpx import ASGITransport, AsyncClient

import agent
from conftest import import_gateway
from test_push import SEED, _state, _lend_to_bound_worker
from tpi_common import firmas, keys


def route(action):
    return "/tasks/next" if action == "next" else f"/tasks/t0/{action}"


async def call(http, action, params):
    return await http.request("GET" if action == "next" else "POST", route(action), params=params)


def signed(action, seed=SEED, **changes):
    detail = "cpu" if action == "next" else ""
    return {"miner_id": "cpu-1", **agent.sign_task_request(
        seed, 2026, "cpu-1", action, "" if action == "next" else "t0", detail, **changes)}


@pytest.mark.parametrize("action", ["next", "renew", "release"])
def test_token_compartido_sin_firma_o_con_clave_ajena_no_toca_lease(redis_db, monkeypatch, action):
    gw = import_gateway()

    async def go():
        async with redis_db() as r:
            exchange = _state(gw, monkeypatch, r)
            await _lend_to_bound_worker(gw, r)
            lease = await r.get(keys.lease("t0"))
            deadline = await r.zscore(keys.LEASE_DEADLINES, "t0")
            async with AsyncClient(transport=ASGITransport(app=gw.app), base_url="http://test",
                                   headers={"Authorization": "Bearer secreto"}) as http:
                for params in ({"miner_id": "cpu-1"}, signed(action, seed=b"\xff" * 32)):
                    assert (await call(http, action, params)).status_code == 401
            assert await r.get(keys.lease("t0")) == lease
            assert await r.zscore(keys.LEASE_DEADLINES, "t0") == deadline
            assert not await r.exists(keys.miner_expired("cpu-1"))
            assert not await r.exists(keys.miner_draining("cpu-1"))
            assert exchange.published == []
    asyncio.run(go())


@pytest.mark.parametrize("action", ["next", "renew", "release"])
def test_firma_valida_funciona_una_sola_vez(redis_db, monkeypatch, action):
    gw = import_gateway()

    async def go():
        async with redis_db() as r:
            _state(gw, monkeypatch, r)
            await _lend_to_bound_worker(gw, r)
            take = AsyncMock(return_value={"task_id": "nueva"})
            monkeypatch.setattr(gw, "take_task", take)
            params = signed(action)
            async with AsyncClient(transport=ASGITransport(app=gw.app), base_url="http://test",
                                   headers={"Authorization": "Bearer secreto"}) as http:
                assert (await call(http, action, params)).status_code == 200
                assert (await call(http, action, params)).status_code == 401
            if action == "next":
                take.assert_awaited_once_with("cpu-1", "cpu")
            if action == "release":
                assert not await r.exists(keys.lease("t0"))
    asyncio.run(go())


def test_firma_cubre_parametros_vencimiento_y_nonce_atomico(redis_db, monkeypatch):
    gw = import_gateway()

    async def go():
        async with redis_db() as r:
            _state(gw, monkeypatch, r)
            await _lend_to_bound_worker(gw, r)
            take = AsyncMock(return_value={"task_id": "nueva"})
            monkeypatch.setattr(gw, "take_task", take)
            async with AsyncClient(transport=ASGITransport(app=gw.app), base_url="http://test",
                                   headers={"Authorization": "Bearer secreto"}) as http:
                assert (await call(http, "next", signed("next") | {"kind": "gpu"})).status_code == 401
                assert (await call(http, "release", signed("renew"))).status_code == 401
                assert (await call(http, "release", signed("release") | {"reason": "shutdown"})).status_code == 401
                assert (await call(http, "renew", signed("renew", timestamp=int(time.time()) - 61))).status_code == 401
                assert (await call(http, "renew", signed("renew", timestamp=int(time.time()) + 120))).status_code == 401
                params = signed("next")
                replies = await asyncio.gather(*(call(http, "next", params) for _ in range(10)))
                assert sorted(r.status_code for r in replies) == [200] + [401] * 9
                take.assert_awaited_once()
    asyncio.run(go())


def test_agente_firma_operaciones_y_parametros_del_gateway(monkeypatch):
    monkeypatch.setattr(agent, "load_key", lambda _: SEED)
    calls = []

    class Gateway:
        def call(self, method, path):
            calls.append((method, path))
            return 200, {}

    miner = agent.Miner(Gateway(), [], "cpu-1", "cpu", 10, 5)
    miner.next_task()
    miner.task_request("renew", "t0")
    miner.release("t0", "shutdown")
    for (method, url), action, task, detail in zip(calls, ["next", "renew", "release"], ["", "t0", "t0"], ["cpu", "", "shutdown"]):
        query = agent.urllib.parse.parse_qs(agent.urllib.parse.urlsplit(url).query)
        assert method == ("GET" if action == "next" else "POST")
        message = firmas.task_request_message("cpu-1", action, task, detail, int(query["timestamp"][0]), query["request_id"][0])
        assert firmas.verify(agent.ed25519_public(SEED).hex(), message, query["signature"][0])
