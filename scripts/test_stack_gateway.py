"""Loopback TEST ingress; forwards only to runner:8000 on the private network."""

from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MAX_REQUEST = 16_384
MAX_RESPONSE = 1_048_576


class Gateway(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass  # No bearer, URL, user input or access-log capture.

    def forward(self):
        if not self.path.startswith("/") or self.path.startswith("//"):
            self.send_error(400)
            return
        if self.headers.get("Transfer-Encoding"):
            self.send_error(400)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 <= length <= MAX_REQUEST:
            self.send_error(413)
            return
        connection = HTTPConnection("runner", 8000, timeout=10)
        try:
            headers = {
                k: v
                for k, v in self.headers.items()
                if k.lower() in {"authorization", "content-type", "if-match"}
            }
            connection.request(self.command, self.path, self.rfile.read(length), headers)
            response = connection.getresponse()
            body = response.read(MAX_RESPONSE + 1)
            if len(body) > MAX_RESPONSE:
                self.send_error(502)
                return
            self.send_response(response.status)
            for k, v in response.getheaders():
                if k.lower() in {"content-type", "etag", "cache-control"}:
                    self.send_header(k, v)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except (OSError, ValueError):
            self.send_error(502)
        finally:
            connection.close()

    do_GET = forward
    do_POST = forward
    do_PUT = forward
    do_PATCH = forward
    do_DELETE = forward


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), Gateway).serve_forever()
