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
        if not auth.startswith("Bearer "):
            return None, 401, "unauthenticated"
        token = auth[7:].strip()
        st = get_state()
        if token == st.get("feed_token"):
            return ("feed", token), 200, None
        if token == st.get("scanner_token"):
            return ("scanner", token), 200, None
        if token == st.get("ops_token"):
            return ("ops", token), 200, None
        for tid, tok in st.get("teams", {}).items():
            if token == tok:
                return ("team", tid), 200, None
        return None, 401, "unauthenticated"

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path == '/health':
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'OK')
            return
        elif path == '/_test/export':
            st = get_state()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(st).encode('utf-8'))
            return

        self.send_response(404)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"error": {"code": "not_found", "message": "not found"}}).encode('utf-8'))

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path
        content_length = int(self.headers.get('Content-Length', 0))
        body_bytes = self.rfile.read(content_length) if content_length > 0 else b''

        if path == '/_test/reset':
            try:
                data = json.loads(body_bytes.decode('utf-8')) if body_bytes else {}
            except Exception:
                self.send_error_resp(422, "validation_failed", "invalid json")
                return

            # Validate reset body
            if not isinstance(data, dict):
                self.send_error_resp(422, "validation_failed", "body must be object")
                return
            
            teams = data.get("teams")
            deployments = data.get("deployments")
            feed_token = data.get("feed_token")
            scanner_token = data.get("scanner_token")
            ops_token = data.get("ops_token")

            if not isinstance(teams, list) or not isinstance(deployments, list):
                self.send_error_resp(422, "validation_failed", "teams and deployments required")
                return
            if not isinstance(feed_token, str) or not isinstance(scanner_token, str) or not isinstance(ops_token, str):
                self.send_error_resp(422, "validation_failed", "tokens required")
                return

            team_ids = set()
            teams_map = {}
            for t in teams:
                if not isinstance(t, dict):
                    self.send_error_resp(422, "validation_failed", "team must be dict")
                    return
                tid = t.get("team_id")
                tok = t.get("token")
                if not tid or not tok or not isinstance(tid, str) or not isinstance(tok, str):
                    self.send_error_resp(422, "validation_failed", "invalid team fields")
                    return
                team_ids.add(tid)
                teams_map[tid] = tok

            deployments_map = {}
            for d in deployments:
                if not isinstance(d, dict):
                    self.send_error_resp(422, "validation_failed", "deployment must be dict")
                    return
                did = d.get("deployment_id")
                dtid = d.get("team_id")
                crit = d.get("criticality")
                wins = d.get("windows")
                if not did or not dtid or dtid not in team_ids:
                    self.send_error_resp(422, "validation_failed", "invalid deployment reference")
                    return
                if not isinstance(crit, int) or not (1 <= crit <= 5):
                    self.send_error_resp(422, "validation_failed", "invalid criticality")
                    return
                if not isinstance(wins, list) or not wins or not all(isinstance(w, int) and 0 <= w <= 6 for w in wins):
                    self.send_error_resp(422, "validation_failed", "invalid windows")
                    return
                deployments_map[did] = {
                    "deployment_id": did,
                    "team_id": dtid,
                    "criticality": crit,
                    "windows": sorted(list(set(wins))),
                    "packages": [],
                    "last_scan_day": None
                }

            new_state = {
                "teams": teams_map,
                "deployments": deployments_map,
                "feed_token": feed_token,
                "scanner_token": scanner_token,
                "ops_token": ops_token,
                "highest_day": 0,
                "releases": [],
                "advisories": [],
                "scans": {},
                "changes": {},
                "plans": {},
                "tokens_history": {},
                "idempotency": {}
            }
            save_state(new_state)
            self.send_response(204)
            self.end_headers()
            return

        elif path == '/_test/import':
            try:
                data = json.loads(body_bytes.decode('utf-8')) if body_bytes else {}
            except Exception:
                self.send_error_resp(422, "validation_failed", "invalid json")
                return
            if not isinstance(data, dict) or "teams" not in data or "deployments" not in data:
                self.send_error_resp(422, "validation_failed", "invalid import state")
                return
            save_state(data)
            self.send_response(204)
            self.end_headers()
            return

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
