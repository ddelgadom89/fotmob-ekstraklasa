"""
Prueba de SofaScore: qué datos de pases nos da la API (mapa de pases, pases clave, progresivos…).
No guarda datos de temporada: solo una muestra de cada endpoint en data/probe/ para ver su estructura.
"""
import json
import os
import time

from curl_cffi import requests

BASE = "https://api.sofascore.com/api/v1"
TID = 202  # Ekstraklasa
OUT = "data/probe"
os.makedirs(OUT, exist_ok=True)
s = requests.Session(impersonate="chrome")
s.headers.update({"Referer": "https://www.sofascore.com/", "Accept": "application/json"})
log = []


def get(name, url, params=None, save=True):
    try:
        r = s.get(url, params=params, timeout=30)
        st = r.status_code
        j = r.json() if st == 200 else None
    except Exception as e:  # noqa: BLE001
        st, j = f"error {e}", None
    keys = list(j.keys())[:15] if isinstance(j, dict) else None
    print(f"{st}  {name}  {url}  keys={keys}")
    log.append(dict(name=name, url=url, status=str(st), keys=keys))
    if j is not None and save:
        txt = json.dumps(j, ensure_ascii=False)[:60000]  # muestra recortada
        open(f"{OUT}/{name}.json", "w", encoding="utf-8").write(txt)
    time.sleep(1.2)
    return j


seasons = get("seasons", f"{BASE}/unique-tournament/{TID}/seasons")
if not seasons:
    print("SofaScore no responde desde GitHub (bloqueo). Fin de la prueba.")
else:
    sid = seasons["seasons"][0]["id"]
    st = get("season_passing", f"{BASE}/unique-tournament/{TID}/season/{sid}/statistics",
             {"limit": 20, "offset": 0, "order": "-accuratePasses", "accumulation": "total", "group": "passing"})
    pid = st["results"][0]["player"]["id"] if st and st.get("results") else None
    if pid:
        p = f"{BASE}/player/{pid}/unique-tournament/{TID}/season/{sid}"
        get("player_season_stats", f"{p}/statistics/overall")
        get("player_heatmap", f"{p}/heatmap/overall")
        for v in ("pass-map/overall", "passmap/overall", "passes/overall", "pass-zones/overall"):
            get("player_" + v.replace("/", "_").replace("-", "_"), f"{p}/{v}")
        ev = get("player_events", f"{BASE}/player/{pid}/events/last/0")
        eid = ev["events"][-1]["id"] if ev and ev.get("events") else None
        if eid:
            e = f"{BASE}/event/{eid}/player/{pid}"
            get("event_player_statistics", f"{e}/statistics")
            get("event_player_heatmap", f"{e}/heatmap")
            get("event_player_rating_breakdown", f"{e}/rating-breakdown")
            get("event_shotmap", f"{BASE}/event/{eid}/shotmap")
json.dump(log, open(f"{OUT}/_log.json", "w"), indent=1)
