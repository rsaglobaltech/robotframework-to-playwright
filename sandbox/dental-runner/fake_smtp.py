"""Stands in for smtp.gmail.com, where the application sends mail with real credentials. Accepts everything and keeps nothing."""
import socketserver
import ssl


class Mail(socketserver.StreamRequestHandler):
    def handle(self):
        say = lambda text: self.wfile.write(text.encode() + b"\r\n")
        say("220 fake")
        while line := self.rfile.readline():
            verb = line[:4].upper()
            if verb == b"EHLO":
                say("250-fake\r\n250 AUTH PLAIN")
            elif verb == b"AUTH":
                say("235 ok")
            elif verb == b"DATA":
                say("354 go")
                while self.rfile.readline() not in (b".\r\n", b""):
                    pass
                say("250 discarded")
            elif verb == b"QUIT":
                return say("221 bye")
            else:
                say("250 ok")


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = daemon_threads = True


server = Server(("127.0.0.1", 465), Mail)
context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
context.load_cert_chain("/etc/fake-smtp.crt", "/etc/fake-smtp.key")
server.socket = context.wrap_socket(server.socket, server_side=True)
server.serve_forever()
