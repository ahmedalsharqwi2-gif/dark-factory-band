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
        CREATE TABLE IF NOT EXISTS state (
            key TEXT PRIMARY KEY,
            value TEXT
        )
    """)
    conn.commit()
    conn.close()

init_db()

# Helper validation regexes
VERSION_RE = re.compile(r'^(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})\.(0|[1-9][0-9]{0,8})$')
PACKAGE_RE = re.compile(r'^[a-z0-9][a-z0-9-]{0,63}$')
ID_RE = re.compile(r'^[A-Za-z0-9_.:-]{1,64}$')

def validate_version(v):
    if not isinstance(v, str):
        return False
    return bool(VERSION_RE.match(v))

def parse_version(v):
    return tuple(int(x) for x in v.split('.'))

def compare_versions(v1, v2):
    t1 = parse_version(v1)
    t2 = parse_version(v2)
    if t1 < t2:
        return -1
    elif t1 > t2:
        return 1
    return 0

def validate_package(p):
    if not isinstance(p, str):
        return False
    return bool(PACKAGE_RE.match(p))

def validate_id(i):
    if not isinstance(i, str):
        return False
    return bool(ID_RE.match(i))

class ExposureHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.handle_request('GET')

    def do_POST(self):
        self.handle_request('POST')

    def handle_request(self, method):
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        
        if path == '/health':
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'OK')
            return

        # Simple placeholder app skeleton or full implementation logic
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({"status": "ok", "path": path}).encode('utf-8'))

def run(server_class=HTTPServer, handler_class=ExposureHandler, port=8080):
    server_address = ('', port)
    httpd = server_class(server_address, handler_class)
    httpd.serve_forever()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    run(port=port)
