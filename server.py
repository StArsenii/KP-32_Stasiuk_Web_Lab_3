import ssl, json, urllib.parse, urllib.request, jwt
from http.server import HTTPServer, BaseHTTPRequestHandler
from cryptography import x509
from cryptography.hazmat.backends import default_backend

CASDOOR_URL = "https://localhost:10443"
CLIENT_ID = "e91343f5d7492a956867"
CLIENT_SECRET = "5ce4f63b72603cda35dd0b07937d90f6b89add0e"
REDIRECT_URI = "https://localhost:4443/callback"

with open("casdoor.pem", "rb") as f:
    PUBLIC_KEY = x509.load_pem_x509_certificate(f.read(), default_backend()).public_key()

def get_cookie(cookie_header, name):
    if cookie_header:
        for part in cookie_header.split(';'):
            if part.strip().startswith(name + '='):
                return part.strip()[len(name) + 1:]
    return None

class OIDCHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path

        if path == '/':
            self.send_response(200)
            self.send_header('Content-type', 'text/html; charset=utf-8')
            self.end_headers()
            with open("index.html", "rb") as f:
                self.wfile.write(f.read())

        elif path == '/login':
            self.send_response(302)
            self.send_header('Location', f"{CASDOOR_URL}/login/oauth/authorize?client_id={CLIENT_ID}&response_type=code&redirect_uri={REDIRECT_URI}&scope=openid+profile&state=lab")
            self.end_headers()

        elif path == '/callback':
            code = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get('code', [None])[0]
            if code:
                data = urllib.parse.urlencode({'grant_type': 'authorization_code', 'client_id': CLIENT_ID, 'client_secret': CLIENT_SECRET, 'code': code}).encode()
                req = urllib.request.Request(f"{CASDOOR_URL}/api/login/oauth/access_token", data=data)
                ctx = ssl._create_unverified_context()
                try:
                    with urllib.request.urlopen(req, context=ctx) as res:
                        token = json.loads(res.read())['access_token']
                        self.send_response(200)
                        self.send_header('Set-Cookie', f'token={token}; Path=/; HttpOnly')
                        self.end_headers()
                        self.wfile.write(b"<script>window.location.replace('/user-info');</script>")
                        return
                except: pass
            self.send_error(400)

        elif path == '/user-info':
            token = get_cookie(self.headers.get('Cookie'), 'token')
            if token:
                try:
                    data = jwt.decode(token, key=PUBLIC_KEY, algorithms=["RS256"], options={"verify_aud": False})
                    self.send_response(200)
                    self.send_header('Content-type', 'text/html; charset=utf-8')
                    self.end_headers()
                    output = f"username: {data.get('name')}<br>userId: {data.get('sub')}"
                    self.wfile.write(output.encode('utf-8'))
                    return
                except: pass
            self.send_error(401)
        else:
            self.send_error(404)

print("https://localhost:4443")

httpd = HTTPServer(('localhost', 4443), OIDCHandler)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
ctx.load_cert_chain("localhost.pem", "localhost-key.pem")
httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
httpd.serve_forever()