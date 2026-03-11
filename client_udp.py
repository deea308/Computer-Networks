# client_udp.py – udp minimal

import socket
import threading

class UDPClient:
    def __init__(self, server_ip, server_port):
        self.server_ip = server_ip
        self.server_port = server_port
        self.sock = None
        self.running = False

    def start(self):
        """Pornește UDP + thread ascultare."""
        if self.running:
            return

        self.running = True
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        # Bind pe orice port liber
        self.sock.bind(("0.0.0.0", 0))

        # Trimitem mesaj SUB (`sub`)
        try:
            self.sock.sendto(b"sub", (self.server_ip, self.server_port))
        except:
            pass

        threading.Thread(target=self.listen, daemon=True).start()

    def listen(self):
        """Ascultă broadcast/mesaje UDP."""
        while self.running:
            try:
                data, addr = self.sock.recvfrom(4096)
                # momentan nu folosim datele
            except:
                break

    def stop(self):
        self.running = False
        try:
            if self.sock:
                self.sock.close()
        except:
            pass
