import socket
import threading
import json

class TCPClient:
    def __init__(self, gui):
        self.gui = gui
        self.sock = None

    def connect(self, host, port):
        self.sock = socket.create_connection((host, port), timeout=2)
        self.sock.settimeout(0.3)

        threading.Thread(target=self.listen, daemon=True).start()

    def send(self, msg: dict):
        try:
            data = json.dumps(msg) + "\n"
            self.sock.sendall(data.encode())
        except:
            self.gui.disconnect()

    def listen(self):
        buf = b""
        try:
            while True:
                try:
                    chunk = self.sock.recv(4096)
                except socket.timeout:
                    continue

                if not chunk:
                    break

                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    try:
                        msg = json.loads(line.decode())
                        self.gui.root.after(0, self.gui.handle_msg, msg)
                    except:
                        continue

        finally:
            self.gui.root.after(0, self.gui.disconnect)
