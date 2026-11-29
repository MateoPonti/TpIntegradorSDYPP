"""Ejecuta bench.py intacto y registra errores HTTP/red con hora UTC y Ray ID, sin reintentar tx."""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request


def traced_post(url, payload, timeout, record):
    start = time.perf_counter()
    stamp = datetime.now(timezone.utc).isoformat()
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    status, ray, error = None, None, None
    try:
        with urllib.request.urlopen(req, timeout=timeout) as response:
            status, ray = response.status, response.headers.get("CF-Ray")
    except urllib.error.HTTPError as exc:
        with exc:
            status, ray = exc.code, exc.headers.get("CF-Ray")
    except OSError as exc:
        error = type(exc).__name__  # no guardar tokens, cuerpo, credenciales ni URL con query
    elapsed = (time.perf_counter() - start) * 1000
    ok = status is not None and 200 <= status < 300
    if not ok:
        record({"utc": stamp, "path": urllib.parse.urlsplit(url).path, "status": status,
                "cf_ray": ray, "error": error, "latency_ms": round(elapsed, 3)})
    return ok, elapsed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, required=True)
    options, bench_args = parser.parse_known_args(argv)
    spec = importlib.util.spec_from_file_location("tpi_bench_traced", Path(__file__).with_name("bench.py"))
    bench = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = bench
    spec.loader.exec_module(bench)
    lock = threading.Lock()
    with options.trace.open("x", encoding="utf-8") as output:
        def record(event):
            with lock:
                output.write(json.dumps(event) + "\n")
                output.flush()
        bench.post_json = lambda url, payload, timeout: traced_post(url, payload, timeout, record)
        bench.main(bench_args)


if __name__ == "__main__":
    main()
