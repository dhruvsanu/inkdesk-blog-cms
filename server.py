"""InkDesk local, single-user SQLite CMS. Run: python server.py."""
import json
import re
import sqlite3
import uuid
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
FIELDS = ('title', 'category', 'author', 'summary', 'body', 'status')
LIMITS = {'title': 120, 'author': 80, 'summary': 300, 'body': 20000}
CATEGORIES = {'Development', 'Design', 'Learning'}
STATIC = {'/': ('index.html', 'text/html'), '/index.html': ('index.html', 'text/html'),
          '/app.js': ('app.js', 'text/javascript'), '/style.css': ('style.css', 'text/css'),
          '/seed.json': ('seed.json', 'application/json')}

def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    return db

def initialize(path):
    with connect(path) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS posts (
            id TEXT PRIMARY KEY, title TEXT NOT NULL, category TEXT NOT NULL,
            author TEXT NOT NULL, summary TEXT NOT NULL, body TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('draft','published')), updated TEXT NOT NULL)""")
        db.execute("CREATE TABLE IF NOT EXISTS metadata (key TEXT PRIMARY KEY)")
        if not db.execute("SELECT 1 FROM metadata WHERE key='seeded'").fetchone():
            rows = json.loads((ROOT/'seed.json').read_text())
            db.executemany('INSERT INTO posts VALUES (:id,:title,:category,:author,:summary,:body,:status,:updated)', rows)
            db.execute("INSERT INTO metadata VALUES ('seeded')")

def validate(payload):
    if not isinstance(payload, dict) or set(payload) != set(FIELDS):
        raise ValueError('All six article fields are required.')
    if any(not isinstance(payload[k], str) or not payload[k].strip() for k in FIELDS):
        raise ValueError('Article fields must be non-empty text.')
    clean = {k: payload[k].strip() for k in FIELDS}
    if any(len(clean[k]) > n for k,n in LIMITS.items()):
        raise ValueError('One or more fields exceed their length limit.')
    if clean['category'] not in CATEGORIES or clean['status'] not in {'draft','published'}:
        raise ValueError('Invalid category or status.')
    return clean

def make_server(db_path=ROOT/'inkdesk.db', port=8080):
    initialize(db_path)
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, body, mime='application/json'):
            content = json.dumps(body).encode() if mime == 'application/json' else body
            self.send_response(status)
            self.send_header('Content-Type', mime+'; charset=utf-8')
            self.send_header('Content-Length', str(len(content)))
            self.send_header('X-Content-Type-Options','nosniff')
            self.send_header('Cache-Control','no-store')
            self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(content)
        def error(self, status, msg):
            self.respond(status, {'error':msg})
        def do_GET(self):
            path = urlsplit(self.path).path
            if path in STATIC:
                name,mime=STATIC[path]
                content=(ROOT/name).read_bytes()
                self.respond(200, json.loads(content) if mime=='application/json' else content, mime)
            elif path in ('/api/posts','/api/admin/posts'):
                sql='SELECT * FROM posts'
                if path=='/api/posts': sql+=" WHERE status='published'"
                with connect(db_path) as db:
                    rows=[dict(r) for r in db.execute(sql+' ORDER BY updated DESC, rowid DESC')]
                self.respond(200,rows)
            else:
                self.error(404,'Not found.')
        def write(self, method):
            # Reject cross-origin browser mutations, including DNS rebinding.
            host=self.headers.get('Host','')
            if host not in {f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'}:
                return self.error(403,'Local workspace only.')
            origin=self.headers.get('Origin')
            if origin and origin != 'http://'+host:
                return self.error(403,'Cross-origin request denied.')
            path=urlsplit(self.path).path
            match=re.fullmatch(r'/api/admin/posts(?:/([A-Za-z0-9-]{1,80}))?',path)
            if not match or (method=='POST') != (match.group(1) is None):
                return self.error(404,'Not found.')
            ident=match.group(1)
            if method != 'DELETE':
                try:
                    if self.headers.get_content_type() != 'application/json':
                        raise ValueError('Expected JSON.')
                    size=int(self.headers.get('Content-Length','0'))
                    if not 0<size<=100000: raise ValueError('Invalid request size.')
                    payload=validate(json.loads(self.rfile.read(size)))
                except (ValueError, UnicodeError) as e:
                    return self.error(400,str(e))
            with connect(db_path) as db:
                if method=='POST':
                    ident=str(uuid.uuid4())
                    db.execute('INSERT INTO posts VALUES (?,?,?,?,?,?,?,?)',
                               (ident, *(payload[k] for k in FIELDS), date.today().isoformat()))
                    return self.respond(201,{'id':ident})
                if method=='PUT':
                    result=db.execute('UPDATE posts SET title=?,category=?,author=?,summary=?,body=?,status=?,updated=? WHERE id=?',
                                      (*(payload[k] for k in FIELDS),date.today().isoformat(),ident))
                else:
                    result=db.execute('DELETE FROM posts WHERE id=?',(ident,))
                if not result.rowcount: return self.error(404,'Article not found.')
                self.respond(200,{'id':ident})
        def do_POST(self): self.write('POST')
        def do_PUT(self): self.write('PUT')
        def do_DELETE(self): self.write('DELETE')
    return ThreadingHTTPServer(('127.0.0.1',port),Handler)

if __name__=='__main__':
    server=make_server()
    print('InkDesk: http://127.0.0.1:8080')
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
