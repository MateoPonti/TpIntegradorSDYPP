import importlib.util
import io
from pathlib import Path
import urllib.error

spec = importlib.util.spec_from_file_location("trace_bench", Path(__file__).resolve().parents[1] / "loadtest/trace_bench.py")
trace = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trace)


def test_error_registra_ray_y_estado_sin_reintentar_ni_filtrar_cuerpo(monkeypatch):
    calls, events = [], []
    def fail(req, timeout):
        calls.append(req)
        raise urllib.error.HTTPError(req.full_url, 403, "blocked", {"CF-Ray": "ray-test"}, io.BytesIO(b"private"))
    monkeypatch.setattr(trace.urllib.request, "urlopen", fail)
    ok, elapsed = trace.traced_post("https://test/transactions?token=secreto", {"amount": 1}, 5, events.append)
    assert not ok and elapsed >= 0 and len(calls) == 1
    assert events[0]["status"] == 403 and events[0]["cf_ray"] == "ray-test"
    assert "secreto" not in str(events) and "amount" not in str(events) and "private" not in str(events)


def test_error_de_red_sin_ray_no_se_atribuye_a_cloudflare(monkeypatch):
    def fail(*args, **kwargs):
        raise TimeoutError()
    monkeypatch.setattr(trace.urllib.request, "urlopen", fail)
    events = []
    ok, _ = trace.traced_post("https://test/transactions", {}, 5, events.append)
    assert not ok and events[0]["status"] is None and events[0]["cf_ray"] is None
    assert events[0]["error"] == "TimeoutError"
