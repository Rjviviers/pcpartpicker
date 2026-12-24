"""PC parts list. Run this file, then use the page it opens in your browser."""
import json
import os
import sys
import threading
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import reader
import share
import specs

HERE = Path(__file__).resolve().parent
DATA = HERE / "data.json"
PORT = int(os.environ.get("PC_PARTS_PORT", "8765"))
HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}

SOCKETS = list(specs.CHIPSETS)
GPU_BRANDS = ["NVIDIA", "AMD", "Intel"]

lock = threading.Lock()
state = {"running": False, "step": "", "done": 0, "total": 0, "pages": 0, "errors": []}
data = {"listings": {}, "updated": {}, "cache": {}, "build": {"budget": None, "parts": []}, "wants": {}}
seen = 0  # when data.json was last read or written here


def load():
    """Read data.json if another copy of the app (or nobody yet) has changed it since."""
    global seen
    if DATA.exists() and DATA.stat().st_mtime_ns != seen:
        seen = DATA.stat().st_mtime_ns
        try:
            data.update(json.loads(DATA.read_text(encoding="utf-8")))
        except ValueError:
            print("data.json could not be read, starting with an empty list.")


def save():
    global seen
    tmp = DATA.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(DATA)
    seen = DATA.stat().st_mtime_ns


def refresh(kinds):
    def loaded():
        with lock:
            state["pages"] += 1
    get = reader.SlowGetter(loaded)
    try:
        for kind in kinds:
            for slug in reader.SECTIONS[kind]:
                with lock:
                    state["step"] = kind
                    cache = dict(data["cache"])
                try:
                    rows = reader.read_section(kind, slug, get, cache)
                except Exception as e:  # keep the old listings for this section
                    with lock:
                        state["errors"].append(f"{kind} ({slug}): {e}")
                else:
                    with lock:
                        load()
                        data["listings"][slug] = rows
                        data["updated"][slug] = datetime.now(timezone.utc).isoformat()
                        data["cache"] = {**data["cache"], **cache}
                        save()
                with lock:
                    state["done"] += 1
        with lock:
            live = {r["id"] for rows in data["listings"].values() for r in rows}
            data["cache"] = {k: v for k, v in data["cache"].items() if k in live}
            save()
    except Exception as e:
        with lock:
            state["errors"].append(f"Refresh stopped: {e}")
    finally:
        with lock:
            state["running"] = False


def start_refresh(kinds):
    with lock:
        if state["running"]:
            return False
        state.update(running=True, step="", done=0, pages=0, errors=[],
                     total=sum(len(reader.SECTIONS[k]) for k in kinds))
    threading.Thread(target=refresh, args=(kinds,), daemon=True).start()
    return True


def key_of(row):
    return f"{row['id']}|{row['type']}|{row['item']}"


def amount(v):
    if v is None or (type(v) in (int, float) and 0 <= v <= 10_000_000):
        return round(v) if v is not None else None
    raise ValueError


def clean_wants(w):
    """Keep only known requirements that are set. Raises ValueError on a bad one."""
    choices = {"socket": SOCKETS, "ddr": [3, 4, 5],
               "storage_kind": ["SSD", "NVMe SSD"]}
    out = {}
    for key, allowed in choices.items():
        if w.get(key) is not None:
            if w[key] not in allowed:
                raise ValueError
            out[key] = w[key]
    cards = [w["gpu"]] if isinstance(w.get("gpu"), str) else w.get("gpu") or []
    if not isinstance(cards, list) or any(c not in ["none", *GPU_BRANDS, *specs.GPU_NAMES] for c in cards):
        raise ValueError
    if cards:
        out["gpu"] = ["none"] if "none" in cards else cards
    for key in ("ram_gb", "ram_speed", "storage_gb"):
        if amount(w.get(key)):
            out[key] = amount(w[key])
    caps = {k: amount(v) for k, v in w.get("max", {}).items() if k in reader.SECTIONS and v is not None}
    return {**out, "max": caps} if caps else out


def change_build(change):
    """Add, remove, reprice or clear parts, or set the budget or requirements. Returns an error message or None."""
    load()
    build = data["build"]
    if "budget" in change:
        build["budget"] = amount(change["budget"])
    elif "wants" in change:
        data["wants"] = clean_wants(change["wants"])
    elif change.get("clear") is True:
        build["parts"] = []
    elif "add" in change:
        row = next((r for rows in data["listings"].values() for r in rows if key_of(r) == change["add"]), None)
        if row is None:
            return "That listing is no longer in the list."
        build["parts"] = [p for p in build["parts"] if key_of(p) != key_of(row)
                          and not (p["type"] == row["type"] and row["type"] in specs.SINGLE)]
        build["parts"].append({**row, "paid": None})
    elif "remove" in change:
        build["parts"] = [p for p in build["parts"] if key_of(p) != change["remove"]]
    elif "price" in change:
        for p in build["parts"]:
            if key_of(p) == change["price"]:
                p["paid"] = amount(change.get("value"))
    else:
        return "Unknown change."
    save()
    return None


def snapshot():
    with lock:
        load()
        build = data["build"]
        shown, rows = set(), []
        for kind, slugs in reader.SECTIONS.items():
            for slug in slugs:
                for r in data["listings"].get(slug, []):
                    key = (r["id"], r["item"], r["price"])
                    if key not in shown and reader.recent(r["posted"]):
                        shown.add(key)
                        clash = specs.conflicts(build["parts"], r) if build["parts"] else []
                        spec = specs.specs(r)
                        level, why = specs.meets(r, data["wants"])
                        rows.append({**r, "key": key_of(r), "clash": clash, "meets": level, "why": why,
                                     "spec": {} if spec.get("accessory") else spec})
        live = {r["key"]: r for r in rows}
        parts = [{**p, "key": key_of(p), "listed": key_of(p) in live,
                  "now": live.get(key_of(p), p)["price"]} for p in build["parts"]]
        prices = [p["paid"] if p["paid"] is not None else p["now"] for p in parts]
        plan = {"budget": build["budget"], "parts": parts, "checks": specs.check(build["parts"]),
                "total": sum(x for x in prices if x is not None), "unpriced": sum(x is None for x in prices)}
        updated = {k: min((data["updated"][s] for s in slugs if s in data["updated"]), default=None)
                   for k, slugs in reader.SECTIONS.items()}
        picks, notes = specs.suggest(build["parts"], rows, data["wants"])
        return {"listings": rows, "updated": updated, "status": dict(state), "build": plan,
                "wants": data["wants"], "picks": [r["key"] for r in picks], "notes": notes,
                "options": {"sockets": SOCKETS, "brands": GPU_BRANDS, "gpus": list(specs.GPU_NAMES)}}


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):  # only this computer's own page may talk to the app
        if self.headers.get("Host") in HOSTS:
            return True
        self.reply(403, {"error": "forbidden"})
        return False

    def do_GET(self):
        if not self.allowed():
            return
        if self.path == "/":
            self.reply(200, (HERE / "index.html").read_bytes(), "text/html")
        elif self.path == "/api/listings":
            self.reply(200, snapshot())
        elif self.path == "/api/share":
            self.reply(200, share.page(snapshot()["build"], list(reader.SECTIONS)).encode(), "text/html")
        elif self.path == "/api/status":
            with lock:
                status = dict(state)
            self.reply(200, status)
        else:
            self.reply(404, {"error": "not found"})

    def do_POST(self):
        if not self.allowed():
            return
        if self.path not in ("/api/refresh", "/api/build") or self.headers.get("X-Parts-List") != "1":
            return self.reply(404, {"error": "not found"})
        try:
            size = min(int(self.headers.get("Content-Length") or 0), 10_000)
            body = json.loads(self.rfile.read(size) or b"{}")
            kind = body.get("type")
            if self.path == "/api/build":
                with lock:
                    error = change_build(body)
                return self.reply(400, {"error": error}) if error else self.reply(200, snapshot())
        except (ValueError, AttributeError, OverflowError):
            return self.reply(400, {"error": "bad request"})
        if kind and kind not in reader.SECTIONS:
            return self.reply(400, {"error": "unknown part type"})
        started = start_refresh([kind] if kind else list(reader.SECTIONS))
        self.reply(202 if started else 409, {"started": started})

    def log_message(self, *args):
        pass


def main():
    load()
    url = f"http://127.0.0.1:{PORT}/"
    # On Windows, address reuse would let two copies share the port
    ThreadingHTTPServer.allow_reuse_address = os.name != "nt"
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError:
        print(f"The app looks like it is already running. Opening {url}")
        webbrowser.open(url)
        return
    print(f"PC parts list is running at {url}\nClose this window to stop it.")
    if "--no-browser" not in sys.argv:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
