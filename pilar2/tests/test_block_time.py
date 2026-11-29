"""El prefijo automático debe presupuestar el tiempo real, además del PoW."""
import asyncio
import json
import time
from unittest.mock import AsyncMock

from pool import decision
from pool import main as pool
from tpi_common import keys


def samples(now):
    return [{"prefix": "0" * 8, "duration_seconds": 14.0, "hashrate_at_start": 1e9,
             "timestamp": now - i, "rearmed": 0} for i in range(3)]


def test_gpu_rapida_baja_prefijo_si_bloques_reales_tardan_14_segundos():
    overhead, count = decision.block_overhead(samples(100), 100, 300)
    assert count == 3 and 9 < overhead < 10
    assert decision.choose_prefix_len(8, 1e9, 10, 1, 8) == 8  # solo el motor
    assert decision.choose_prefix_len(8, 1e9, 10, 1, 8, overhead_seconds=overhead) == 7
    assert decision.choose_prefix_len(7, 1e9, 10, 1, 8, overhead_seconds=overhead) == 7
    assert decision.choose_prefix_len(8, 0, 10, 1, 8, overhead_seconds=overhead) == 1
    assert decision.choose_prefix_len(8, 1e9, 10, 1, 8, overhead_seconds=12) == 1


def test_descarta_historia_vieja_rearmada_y_sin_datos_y_no_reacciona_a_un_solo_nonce():
    blocks = samples(100)
    assert decision.block_overhead(blocks[:2], 100, 300) == (0, 2)
    assert decision.block_overhead(blocks, 500, 300) == (0, 0)
    invalid = [{"timestamp": 100}, blocks[0] | {"rearmed": 1},
               blocks[0] | {"duration_seconds": float("nan")}, blocks[0] | {"hashrate_at_start": 0}]
    assert decision.block_overhead(invalid, 100, 300) == (0, 0)
    lucky = [b | {"duration_seconds": 1.0} for b in blocks]
    assert decision.block_overhead(lucky, 100, 300) == (0, 3)


def test_pool_publica_prefijo_corregido_y_respeta_modo_fijo(redis_db, monkeypatch):
    async def go():
        async with redis_db() as r:
            now = time.time()
            monkeypatch.setattr(pool, "MODE", "auto")
            monkeypatch.setattr(pool, "measure", AsyncMock(return_value=[{
                "miner_id": "gpu", "kind": "gpu", "hashrate": 1e9, "source": "shares", "quarantined": False,
                "motor": 1e9, "efectivo": 1e9, "calibrated": None, "declared": 1e9}]))
            monkeypatch.setattr(pool.rabbit, "queue_length", AsyncMock(return_value=0))
            await r.rpush(keys.CHAIN, "g", "b1", "b2", "b3")
            for i, block in enumerate(samples(now), 1):
                await r.set(keys.block(i), json.dumps(block))
            await r.set(keys.POOL_PLAN, json.dumps({"prefix": "0" * 8}))
            await pool.tick(r, None)
            plan = json.loads(await r.get(keys.POOL_PLAN))
            assert plan["prefix"] == "0" * 7 and plan["block_time_samples"] == 3
            monkeypatch.setattr(pool, "MODE", "fixed")
            monkeypatch.setattr(pool, "DIFFICULTY_PREFIX", "0" * 8)
            await pool.tick(r, None)
            assert json.loads(await r.get(keys.POOL_PLAN))["prefix"] == "0" * 8
    asyncio.run(go())
