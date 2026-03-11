import socket
import threading
from protocol import encode, decode
from game import DuelGame

TCP_PORT = 5000
UDP_PORT = 5001
BUFFER = 4096

class DuelRoom:
    def __init__(self, name):
        self.name = name
        self.player1 = None
        self.player2 = None

        self.name1 = None
        self.name2 = None

        self.word_p1 = None
        self.word_p2 = None

        self.game_p1 = None
        self.game_p2 = None

        self.rematch_p1 = False
        self.rematch_p2 = False

    def both_connected(self):
        return self.player1 is not None and self.player2 is not None

    def both_words_set(self):
        return self.word_p1 is not None and self.word_p2 is not None

    def both_ready_for_rematch(self):
        return self.rematch_p1 and self.rematch_p2


rooms = {}
lock = threading.Lock()


def send(conn, msg):
    try:
        conn.sendall(encode(msg))
    except:
        pass


def finish_game(room):
    """ Decide winner instant, corect, pentru toate cazurile """

    g1 = room.game_p1
    g2 = room.game_p2

    # Caz 1: Cineva pierde înainte de final (6 greșeli)
    if g1.is_loser() and not g2.is_loser():
        winner = room.name2
        loser = room.name1
    elif g2.is_loser() and not g1.is_loser():
        winner = room.name1
        loser = room.name2

    # Caz 2: Cineva ghicește primul (victorie instant)
    elif g1.is_winner() and not g2.is_winner():
        winner = room.name1
        loser = room.name2
    elif g2.is_winner() and not g1.is_winner():
        winner = room.name2
        loser = room.name1

    # Caz 3: Amândoi au terminat → comparație greșeli
    else:
        if g1.wrong < g2.wrong:
            winner = room.name1
            loser = room.name2
        elif g2.wrong < g1.wrong:
            winner = room.name2
            loser = room.name1
        else:
            winner = None  # egal
            loser = None

    send(room.player1, {"type": "end", "winner": winner, "loser": loser})
    send(room.player2, {"type": "end", "winner": winner, "loser": loser})


def handle_client(conn, addr):
    room = None
    player_id = None

    try:
        while True:
            raw = conn.recv(BUFFER)
            if not raw:
                break

            for line in raw.split(b"\n"):
                if not line.strip():
                    continue

                msg = decode(line)
                t = msg.get("type")

                if t == "join":
                    name = msg["name"]
                    roomname = msg["room"]

                    with lock:
                        room = rooms.get(roomname)
                        if room is None:
                            room = rooms[roomname] = DuelRoom(roomname)

                        if room.player1 is None:
                            room.player1 = conn
                            room.name1 = name
                            player_id = 1
                            send(conn, {"type": "wait", "msg": "Asteptam adversarul..."})

                        elif room.player2 is None:
                            room.player2 = conn
                            room.name2 = name
                            player_id = 2

                            # ambii conectati → ready
                            send(room.player1, {"type": "ready", "opponent": room.name2})
                            send(room.player2, {"type": "ready", "opponent": room.name1})

                        else:
                            send(conn, {"type": "error", "msg": "Camera este plina"})
                            return

                elif t == "set_word":
                    if player_id == 1:
                        room.word_p1 = msg["word"]
                    else:
                        room.word_p2 = msg["word"]

                    if room.both_words_set():
                        room.game_p1 = DuelGame(room.word_p2)
                        room.game_p2 = DuelGame(room.word_p1)

                        send(room.player1, {
                            "type": "state",
                            "masked": room.game_p1.masked,
                            "wrong": room.game_p1.wrong,
                            "max": room.game_p1.max_wrong,
                            "used": "",
                            "opponent": room.name2
                        })

                        send(room.player2, {
                            "type": "state",
                            "masked": room.game_p2.masked,
                            "wrong": room.game_p2.wrong,
                            "max": room.game_p2.max_wrong,
                            "used": "",
                            "opponent": room.name1
                        })

                elif t == "guess":
                    ch = msg["ch"].upper()

                    game = room.game_p1 if player_id == 1 else room.game_p2
                    game.guess(ch)

                    send(conn, {
                        "type": "state",
                        **game.state(),
                        "opponent": room.name2 if player_id == 1 else room.name1
                    })

                    # Dacă oricare joc s-a terminat → final instant
                    if room.game_p1.is_finished() or room.game_p2.is_finished():
                        finish_game(room)

                elif t == "rematch":
                    if player_id == 1:
                        room.rematch_p1 = True
                    else:
                        room.rematch_p2 = True

                    if room.both_ready_for_rematch():
                        room.rematch_p1 = room.rematch_p2 = False
                        room.word_p1 = room.word_p2 = None
                        room.game_p1 = room.game_p2 = None

                        send(room.player1, {"type": "ready", "opponent": room.name2})
                        send(room.player2, {"type": "ready", "opponent": room.name1})

                elif t == "leave":
                    break

    finally:
        conn.close()
        with lock:
            if room:
                if room.player1 == conn:
                    room.player1 = None
                elif room.player2 == conn:
                    room.player2 = None


def udp_listener():
    udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp.bind(("0.0.0.0", UDP_PORT))
    while True:
        try:
            udp.recvfrom(BUFFER)
        except:
            break


def start_server():
    threading.Thread(target=udp_listener, daemon=True).start()

    tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    tcp.bind(("0.0.0.0", TCP_PORT))
    tcp.listen(10)

    print(f"SERVER running on TCP {TCP_PORT} | UDP {UDP_PORT}")

    while True:
        conn, addr = tcp.accept()
        threading.Thread(target=handle_client, args=(conn, addr), daemon=True).start()
