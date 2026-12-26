import time, json
from http.server import BaseHTTPRequestHandler, HTTPServer

def health(start, now):
    return {'status': 'ok', 'uptime_seconds': round(max(0, now - start), 2)}

def serve(port=8081):
    start = time.monotonic()

    class Handler(BaseHTTPRequestHandler):

        def do_GET(self):
            if self.path != '/health':
                self.send_error(404)
                return
            body = json.dumps(health(start, time.monotonic())).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    HTTPServer(('127.0.0.1', port), Handler).serve_forever()
if __name__ == '__main__':
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument('--port', type=int, default=8081)
    a = p.parse_args()
    print('Visit /health')
    serve(a.port)
