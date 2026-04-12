import ssl
from http.server import HTTPServer, BaseHTTPRequestHandler


class HelloHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/hello':
            self.send_response(200)
            self.send_header('Content-type', 'text/plain; charset=utf-8')
            self.end_headers()

            response = "Hello from Arsenii Stasiuk KP-32"
            self.wfile.write(response.encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()



server_address = ('localhost', 4443)
httpd = HTTPServer(server_address, HelloHandler)

context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.minimum_version = ssl.TLSVersion.TLSv1_2
context.maximum_version = ssl.TLSVersion.TLSv1_2

context.set_ciphers('AES128-GCM-SHA256:AES256-GCM-SHA384:AES128-SHA256')

context.load_cert_chain(certfile="localhost.pem", keyfile="localhost-key.pem")

httpd.socket = context.wrap_socket(httpd.socket, server_side=True)

print("https://localhost:4443/hello")
httpd.serve_forever()