import sys
import os
import json
import sqlite3
import re
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

DB_PATH = "exposure.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS kv (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

def get_state():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT value FROM kv WHERE key = 'state'")
    row = cur.fetchone()
    conn.close()
    if not row:
        return {
            "teams": {},
            "deployments": {},
            "feed_token": None,
            "scanner_token": None,
            "ops_token": None,
            "highest_day": 0,
            "releases": [],
            "advisories": [],
            "scans": {},
            "changes": {},
            "plans": {},
            "tokens_history": {},
            "idempotency": {}
        }
    return json.loads(row[0])

def save_state(st):
    conn = sqlite3.connect(DB_PATH)
    conn.execute("INSERT OR REPLACE INTO kv (key, value) VALUES ('state', ?)", (json.dumps(st),))
    conn.commit()
    conn.close()

VERSION_RE = re.compile(r'^(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})$')
PACKAGE_RE = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')
ID_RE = re.compile(r'^[A-Za-z0-9_.:-]{1,64}$')

class ExposureHandler(BaseHTTPRequestHandler):
    def authenticate(self):
        auth = self.headers.get("Authorization", "")
        if not auth.startswith("Bearer "): return None, 401, "unauthenticated"
        token = auth[7:].strip(); st = get_state()
        if token == st.get("feed_token"): return ("feed", "feed"), 200, None
        if token == st.get("scanner_token"): return ("scanner", "scanner"), 200, None
        if token == st.get("ops_token"): return ("ops", "ops"), 200, None
        for tid, tok in st.get("teams", {}).items():
            if token == tok: return ("team", tid), 200, None
        return None, 401, "unauthenticated"

    def send_json(self, status, data):
        self.send_response(status); self.send_header('Content-Type', 'application/json'); self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))

    def do_GET(self):
        parsed = urlparse(self.path); path = parsed.path
        if path == '/health':
            self.send_response(200); self.end_headers(); self.wfile.write(b'OK'); return
        elif path == '/_test/export':
            self.send_json(200, get_state()); return
        elif path.startswith('/deployments/') and path.count('/') == 2:
            did = path.split('/')[-1]; auth, status, err = self.authenticate()
            if err: return self.send_error_resp(status, err, err)
            role, ident = auth; st = get_state(); dep = st["deployments"].get(did)
            if not dep or (role == "team" and dep["team_id"] != ident): return self.send_error_resp(404, "not_found", "not found")
            if role not in ["ops", "team"]: return self.send_error_resp(403, "forbidden", "forbidden")
            return self.send_json(200, {"deployment": dep})
        self.send_error_resp(404, "not_found", "not found")

    def do_POST(self):
        parsed = urlparse(self.path); path = parsed.path
        content_length = int(self.headers.get('Content-Length', 0))
        body_bytes = self.rfile.read(content_length) if content_length > 0 else b''
        if path == '/_test/reset':
            try: data = json.loads(body_bytes.decode('utf-8'))
            except: return self.send_error_resp(422, "validation_failed", "bad json")
            teams, deps, ft, stok, ot = data.get("teams"), data.get("deployments"), data.get("feed_token"), data.get("scanner_token"), data.get("ops_token")
            if not isinstance(teams, list) or not isinstance(deps, list) or not ft or not stok or not ot: return self.send_error_resp(422, "validation_failed", "missing")
            t_ids, t_map = set(), {}
            for t in teams:
                tid, tok = t.get("team_id"), t.get("token")
                if not tid or not tok: return self.send_error_resp(422, "validation_failed", "inv team")
                t_ids.add(tid); t_map[tid] = tok
            d_map = {}
            for d in deps:
                did, dtid, crit, wins = d.get("deployment_id"), d.get("team_id"), d.get("criticality"), d.get("windows")
                if not did or dtid not in t_ids or not (1 <= crit <= 5) or not wins: return self.send_error_resp(422, "validation_failed", "inv dep")
                d_map[did] = {"deployment_id": did, "team_id": dtid, "criticality": crit, "windows": sorted(list(set(wins))), "packages": [], "last_scan_day": None}
            save_state({"teams": t_map, "deployments": d_map, "feed_token": ft, "scanner_token": stok, "ops_token": ot, "highest_day": 0, "releases": [], "advisories": [], "scans": {}, "changes": {}, "plans": {}, "tokens_history": {}, "idempotency": {}})
            self.send_response(204); self.end_headers(); return
        elif path == '/_test/import':
            try: data = json.loads(body_bytes.decode('utf-8'))
            except: return self.send_error_resp(422, "validation_failed", "bad json")
            save_state(data); self.send_response(204); self.end_headers(); return
        elif path == '/releases':
            auth, status, err = self.authenticate()
            if err: return self.send_error_resp(status, err, err)
            if auth[0] != "feed": return self.send_error_resp(403, "forbidden", "forbidden")
            key = self.headers.get("Idempotency-Key")
            if not key or not (1 <= len(key) <= 200): return self.send_error_resp(422, "validation_failed", "inv key")
            try: data = json.loads(body_bytes.decode('utf-8'))
            except: return self.send_error_resp(422, "validation_failed", "bad json")
            pkg, ver, day = data.get("package"), data.get("version"), data.get("day")
            if not pkg or not ver or day is None or not PACKAGE_RE.match(pkg) or not VERSION_RE.match(ver) or not isinstance(day, int) or day < 0 or len(data) != 3:
                return self.send_error_resp(422, "validation_failed", "inv fields")
            import hashlib
            h = hashlib.sha256(body_bytes).hexdigest()
            st, fk = get_state(), f"{auth[1]}:{key}"
            if fk in st["idempotency"]:
                r = st["idempotency"][fk]
                if r["path"] != path or r["body_hash"] != h: return self.send_error_resp(409, "idempotency_key_reuse", "reuse")
                return self.send_json(r["status"], r["resp"])
            if day < st["highest_day"]: return self.send_error_resp(409, "stale_time", "stale")
            for r in st["releases"]:
                if r["package"] == pkg and r["version"] == ver: return self.send_error_resp(409, "already_released", "exists")
            rel = {"package": pkg, "version": ver, "day": day}; st["releases"].append(rel)
            if day > st["highest_day"]: st["highest_day"] = day
            st["idempotency"][fk] = {"path": path, "body_hash": h, "status": 201, "resp": {"release": rel}}
            save_state(st); return self.send_json(201, {"release": rel})
        self.send_error_resp(404, "not_found", "not found")

    def send_error_resp(self, status, code, message):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        resp = {"error": {"code": code, "message": message}}
        self.wfile.write(json.dumps(resp).encode('utf-8'))

def run(server_class=HTTPServer, handler_class=ExposureHandler, port=8080):
    server_address = ('', port)
    httpd = server_class(server_address, handler_class)
    httpd.serve_forever()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    run(port=port)
