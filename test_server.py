import json
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from server import make_server, initialize, connect

class CMS(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.path=Path(self.temp.name)/'test.db'
        self.server=make_server(self.path,0)
        self.url=f'http://127.0.0.1:{self.server.server_port}'
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.post={'title':'Test article','category':'Design','author':'Test','summary':'Short summary','body':'A useful body.','status':'draft'}
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.temp.cleanup()
    def req(self,path,method='GET',data=None,headers=None):
        req=Request(self.url+path,data=json.dumps(data).encode() if data is not None else None,
                    method=method,headers={'Content-Type':'application/json',**(headers or {})})
        try:
            with urlopen(req) as r: return r.status,json.loads(r.read())
        except HTTPError as e: return e.code,json.loads(e.read())
    def test_public_excludes_draft(self):
        self.assertEqual(len(self.req('/api/posts')[1]),5)
        self.assertEqual(len(self.req('/api/admin/posts')[1]),6)
    def test_create_and_publish(self):
        code,r=self.req('/api/admin/posts','POST',self.post); self.assertEqual(code,201)
        self.assertNotIn(r['id'],[p['id'] for p in self.req('/api/posts')[1]])
        self.post['status']='published'
        self.assertEqual(self.req('/api/admin/posts/'+r['id'],'PUT',self.post)[0],200)
        self.assertIn(r['id'],[p['id'] for p in self.req('/api/posts')[1]])
    def test_delete(self):
        _,r=self.req('/api/admin/posts','POST',self.post)
        self.assertEqual(self.req('/api/admin/posts/'+r['id'],'DELETE')[0],200)
        self.assertEqual(self.req('/api/admin/posts/'+r['id'],'DELETE')[0],404)
    def test_validation(self):
        self.assertEqual(self.req('/api/admin/posts','POST',{**self.post,'status':'broken'})[0],400)
        self.assertEqual(self.req('/api/admin/posts','POST',{**self.post,'title':'   '})[0],400)
    def test_persistence(self):
        _,r=self.req('/api/admin/posts','POST',self.post)
        initialize(self.path)
        with connect(self.path) as db:
            self.assertEqual(db.execute('SELECT title FROM posts WHERE id=?',(r['id'],)).fetchone()[0],'Test article')
            self.assertEqual(db.execute('SELECT count(*) FROM posts').fetchone()[0],7)
    def test_private_file_not_served(self):
        self.assertEqual(self.req('/inkdesk.db')[0],404)
        self.assertEqual(self.req('/server.py')[0],404)
    def test_origin_guard(self):
        self.assertEqual(self.req('/api/admin/posts','POST',self.post,{'Origin':'https://example.com'})[0],403)

if __name__=='__main__': unittest.main()
