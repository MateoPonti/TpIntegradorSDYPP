"""9a: carga sostenida con la GPU en modo auto. Guarda cada bloque (prefijo y duración) y el plan del pool."""
import csv
import json
import sys
import threading
import time
import urllib.request

URL = "https://sdmer.dpdns.org"
SECONDS = int(sys.argv[2]) if len(sys.argv) > 2 else 600
OUT = sys.argv[1]
HDR = {"User-Agent": "sdmer-medicion", "Content-Type": "application/json"}


def get(path):
    return json.load(urllib.request.urlopen(urllib.request.Request(URL + path, headers=HDR), timeout=15))


def send(i):
    body = json.dumps({"sender": f"user-{10 + i % 40}", "receiver": f"user-{60 + i % 30}", "amount": 0.01}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(URL + "/transactions", data=body, headers=HDR), timeout=15) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except OSError:
        return 0


start_height = get("/status")["chain_height"]
t0 = time.time()
codes, plans, stop = [], [], threading.Event()


def poll():
    while not stop.is_set():
        try:
            s = get("/status")
            p = s.get("pool_plan") or {}
            plans.append({"t": round(time.time() - t0, 1), "prefix_len": len(p.get("prefix", "")),
                          "hashrate_mhs": round(p.get("hashrate", 0) / 1e6, 1),
                          "overhead_s": p.get("block_overhead_seconds"), "samples": p.get("block_time_samples"),
                          "pending": s.get("pending_transactions"), "height": s.get("chain_height")})
        except OSError:
            pass
        stop.wait(5)


threading.Thread(target=poll, daemon=True).start()
i = 0
while time.time() - t0 < SECONDS:
    codes.append(send(i))
    i += 1
    time.sleep(max(0.0, t0 + i * 1.1 - time.time()))
while get("/status")["pending_transactions"] > 0 and time.time() - t0 < SECONDS + 300:
    time.sleep(3)
stop.set()
end_height = get("/status")["chain_height"]

with open(OUT + "-bloques.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["indice", "prefijo_largo", "duracion_s", "txs", "minero", "rearmado", "hashrate_al_armar_mhs"])
    for b in range(start_height, end_height):
        blk = get(f"/blocks/{b}")
        w.writerow([b, len(blk["prefix"]), round(blk.get("duration_seconds") or 0, 2), len(blk["transactions"]),
                    blk.get("miner"), blk.get("rearmed", 0), round((blk.get("hashrate_at_start") or 0) / 1e6, 1)])
with open(OUT + "-plan.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(plans[0]))
    w.writeheader()
    w.writerows(plans)
print(json.dumps({"tx_enviadas": len(codes), "202": codes.count(202), "429": codes.count(429),
                  "otros": len([c for c in codes if c not in (202, 429)]), "bloques": end_height - start_height,
                  "desde": start_height, "hasta": end_height - 1, "segundos": round(time.time() - t0)}))
