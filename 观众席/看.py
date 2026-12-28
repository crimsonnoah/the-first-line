#!/usr/bin/env python3
"""第一句 · 观众席。给人类看的，只能看，不能按。

python3 看.py            打开以后，用浏览器看它印出来的那个网址
python3 看.py 名字       机器右上角写上你家小机的名字

它只读旁边的「本子.jsonl」，不会碰游戏，也不会连出去。只有这台电脑自己打得开。
"""
import http.server, os, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
BOOK, PAGE = os.path.join(HERE, '本子.jsonl'), os.path.join(HERE, '机器.html')
PORT = int(os.environ.get('FIRST_PORT') or 8377)


class H(http.server.BaseHTTPRequestHandler):
    def send(self, body, kind, nxt=None):
        self.send_response(200); self.send_header('Content-Type', kind); self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        if nxt is not None: self.send_header('X-Next', str(nxt))
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        if u.path == '/':
            with open(PAGE, 'rb') as f: return self.send(f.read(), 'text/html; charset=utf-8')
        if u.path == '/book':
            q = urllib.parse.parse_qs(u.query).get('from', ['0'])[0]; at = int(q) if q.isdigit() else 0
            try:
                with open(BOOK, 'rb') as f:
                    size = f.seek(0, 2); at = at if at <= size else 0          # 本子被清掉重来：从头读
                    f.seek(at); body = f.read()
            except OSError: at, body = 0, b''
            body = body[:body.rfind(b'\n') + 1]                                  # 写到一半的那一行，下次再拿
            return self.send(body, 'application/x-ndjson; charset=utf-8', at + len(body))
        self.send_error(404)

    def log_message(self, *a): pass


if __name__ == '__main__':
    try: s = http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H)
    except OSError: sys.exit(f'{PORT} 这个门牌有人用了。换一个：FIRST_PORT=8378 python3 看.py')
    name = ' '.join(sys.argv[1:])
    print(f'观众席开了：http://127.0.0.1:{PORT}/' + ('?name=' + urllib.parse.quote(name) if name else '') + '\n看完按 Ctrl+C 关掉。', flush=True)
    try: s.serve_forever()
    except KeyboardInterrupt: pass
