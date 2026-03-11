import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
import json
import socket
import threading

from client_tcp import TCPClient
from client_udp import UDPClient

TCP_PORT = 5000
UDP_PORT = 5001

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class HangmanGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Spanzuratoarea Duel")
        self.root.geometry("760x600")
        self.root.configure(bg="#ffe6f2")

        # networking (folosim clasele noi!)
        self.tcp = TCPClient(self)
        self.udp = None

        # state
        self.connected = False
        self.game_ended = False

        self.name_var = tk.StringVar(value="Player")
        self.room_var = tk.StringVar(value="duel1")
        self.word_var = tk.StringVar()
        self.server_ip = tk.StringVar(value="10.131.2.244")

        self.state_masked = ""
        self.state_wrong = 0
        self.state_max = 6
        self.state_used = set()
        self.opponent = None

        # UI widgets
        self.canvas = None
        self.kbuttons = {}
        self.mask_lbl = None
        self.stats_lbl = None
        self.used_lbl = None
        self.rematch_btn = None

        self.build_login()

    def clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    # ---------------- LOGIN ----------------
    def build_login(self):
        self.clear()

        frame = ctk.CTkFrame(self.root, fg_color="#ffd6ea", corner_radius=20)
        frame.pack(expand=True, fill="both", padx=30, pady=30)

        title = ctk.CTkLabel(frame, text="Duel Hangman – Conectare",
                             font=("Inter", 26, "bold"), text_color="#b3006b")
        title.pack(pady=(10, 12))

        ctk.CTkLabel(frame, text="IP Server:", font=("Inter", 14),
                     text_color="#b3006b").pack()
        ctk.CTkEntry(frame, textvariable=self.server_ip, width=260,
                     fg_color="white", border_color="#ff99cc").pack(pady=5)

        ctk.CTkLabel(frame, text="Nume jucător:", font=("Inter", 14),
                     text_color="#b3006b").pack(pady=(10, 2))
        ctk.CTkEntry(frame, textvariable=self.name_var, width=260,
                     fg_color="white", border_color="#ff99cc").pack(pady=6)

        ctk.CTkLabel(frame, text="Camera:", font=("Inter", 14),
                     text_color="#b3006b").pack(pady=(10, 2))
        ctk.CTkEntry(frame, textvariable=self.room_var, width=260,
                     fg_color="white", border_color="#ff99cc").pack(pady=6)

        ctk.CTkButton(frame, text="Conecteaza-te",
                      command=self.connect,
                      fg_color="#ff66b3", hover_color="#ff3385",
                      corner_radius=18).pack(pady=15)

    # ---------------- SET WORD ----------------
    def build_setword(self):
        self.clear()

        frame = ctk.CTkFrame(self.root, fg_color="#ffd6ea")
        frame.pack(expand=True, fill="both", padx=20, pady=20)

        ctk.CTkLabel(frame, text=f"Oponent: {self.opponent}",
                     font=("Inter", 18), text_color="#b3006b").pack(pady=6)

        ctk.CTkLabel(frame, text="Alege cuvantul pentru adversar:",
                     font=("Inter", 24), text_color="#b3006b").pack(pady=8)

        entry = ctk.CTkEntry(frame, textvariable=self.word_var, width=380,
                             fg_color="white", border_color="#ff99cc")
        entry.pack(pady=10)
        entry.focus()

        ctk.CTkButton(frame, text="Trimite cuvantul",
                      command=self.send_word,
                      fg_color="#ff66b3", hover_color="#ff3385").pack(pady=10)

    # ---------------- GAME UI ----------------
    def build_game(self):
        self.clear()

        root = ctk.CTkFrame(self.root, fg_color="#ffe6f2")
        root.pack(expand=True, fill="both", padx=10, pady=10)
        root.grid_columnconfigure(0, weight=1)
        root.grid_columnconfigure(1, weight=1)

        top = ctk.CTkFrame(root, fg_color="#ffd6ea")
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        self.header_lbl = ctk.CTkLabel(top, text=f"Vs {self.opponent}",
                                       font=("Inter", 20, "bold"),
                                       text_color="#b3006b")
        self.header_lbl.pack(pady=8)

        canvas_frame = ctk.CTkFrame(root, fg_color="#ffd6ea")
        canvas_frame.grid(row=1, column=0, padx=10, pady=10)
        self.canvas = tk.Canvas(canvas_frame, width=350, height=320,
                                bg="white", highlightthickness=3,
                                highlightbackground="#ff99cc")
        self.canvas.pack()

        info = ctk.CTkFrame(root, fg_color="#ffd6ea")
        info.grid(row=1, column=1, padx=10, pady=10)

        self.mask_lbl = ctk.CTkLabel(info, text="", font=("Consolas", 28),
                                     text_color="#b3006b")
        self.mask_lbl.pack(pady=10)

        self.stats_lbl = ctk.CTkLabel(info, text="Greșeli: 0/6",
                                      font=("Inter", 16), text_color="#b3006b")
        self.stats_lbl.pack(pady=6)

        self.used_lbl = ctk.CTkLabel(info, text="Folosite: -",
                                     font=("Inter", 14), text_color="#b3006b")
        self.used_lbl.pack(pady=6)

        self.rematch_btn = ctk.CTkButton(info, text="Rematch",
                                         state="disabled",
                                         command=self.rematch,
                                         fg_color="#ff66b3",
                                         hover_color="#ff3385")
        self.rematch_btn.pack(pady=8)

        # Keyboard
        kb = ctk.CTkFrame(root, fg_color="#ffe6f2")
        kb.grid(row=2, column=0, columnspan=2, pady=10)

        self.kbuttons = {}
        for row in ["QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM"]:
            r = ctk.CTkFrame(kb, fg_color="#ffe6f2")
            r.pack(pady=5)
            for ch in row:
                b = ctk.CTkButton(r, text=ch, width=36,
                                  fg_color="#ff99cc",
                                  hover_color="#ff66b3",
                                  text_color="white",
                                  command=lambda c=ch: self.guess(c))
                b.pack(side="left", padx=3)
                self.kbuttons[ch] = b

    # ---------------- CONNECT ----------------
    def connect(self):
        if self.connected:
            return

        host = self.server_ip.get()

        # TCP connect (prin clasa separată)
        try:
            self.tcp.connect(host, TCP_PORT)
        except:
            messagebox.showerror("Eroare", "Nu ma pot conecta la server.")
            return

        # UDP subscribe
        self.udp = UDPClient(host, UDP_PORT)
        self.udp.start()

        # send JOIN
        self.tcp.send({
            "type": "join",
            "name": self.name_var.get().strip(),
            "room": self.room_var.get().strip()
        })

        self.connected = True

    # ---------------- SEND WORD ----------------
    def send_word(self):
        w = self.word_var.get().strip()
        if len(w) < 3:
            messagebox.showwarning("Eroare",
                                   "Cuvantul trebuie sa aiba minim 3 caractere.")
            return

        self.tcp.send({"type": "set_word", "word": w})
        messagebox.showinfo("Trimis", "Asteptam adversarul.")

    # ---------------- HANDLE SERVER MSG ----------------
    def handle_msg(self, msg):
        t = msg.get("type")

        if t == "wait":
            messagebox.showinfo("Așteptare", msg.get("msg"))

        elif t == "ready":
            self.opponent = msg["opponent"]
            self.state_used = set()
            self.state_wrong = 0
            self.state_masked = ""
            self.canvas = None
            self.game_ended = False
            self.word_var.set("")
            self.build_setword()

        elif t == "state":
            if not self.canvas:
                self.build_game()

            self.state_masked = msg["masked"]
            self.state_wrong = msg["wrong"]
            self.state_max = msg["max"]
            self.state_used = set(msg["used"].split(",")) if msg["used"] else set()

            self.update_ui()

        elif t == "end":
            if self.game_ended:
                return
            self.game_ended = True

            winner = msg.get("winner")
            if winner is None:
                messagebox.showinfo("Final", "Egalitate!")
            elif winner == self.name_var.get():
                messagebox.showinfo("Final", "Ai castigat! 💗")
            else:
                messagebox.showinfo("Final", "Ai pierdut!")

            self.rematch_btn.configure(state="normal")

        elif t == "error":
            messagebox.showerror("Eroare", msg.get("msg"))

    # ---------------- UPDATE UI ----------------
    def update_ui(self):
        self.mask_lbl.configure(text=" ".join(self.state_masked))
        self.stats_lbl.configure(text=f"Greseli: {self.state_wrong}/{self.state_max}")
        self.used_lbl.configure(text="Folosite: " + ", ".join(sorted(self.state_used)))

        for ch, b in self.kbuttons.items():
            if ch in self.state_used or self.game_ended:
                b.configure(state="disabled")
            else:
                b.configure(state="normal")

        self.draw_hangman(self.state_wrong)

    # ---------------- DRAW HANGMAN ----------------
    def draw_hangman(self, wrong):
        c = self.canvas
        c.delete("all")

        # structura
        c.create_line(40, 300, 330, 300, width=4)
        c.create_line(80, 300, 80, 40, width=4)
        c.create_line(80, 40, 240, 40, width=4)
        c.create_line(240, 40, 240, 70, width=4)

        if wrong > 0: c.create_oval(210, 70, 270, 130, width=4)
        if wrong > 1: c.create_line(240, 130, 240, 210, width=4)
        if wrong > 2: c.create_line(240, 150, 200, 180, width=4)
        if wrong > 3: c.create_line(240, 150, 280, 180, width=4)
        if wrong > 4: c.create_line(240, 210, 210, 260, width=4)
        if wrong > 5: c.create_line(240, 210, 270, 260, width=4)

    # ---------------- GUESS ----------------
    def guess(self, ch):
        if not self.game_ended and ch not in self.state_used:
            self.tcp.send({"type": "guess", "ch": ch})

    # ---------------- REMATCH ----------------
    def rematch(self):
        self.game_ended = False
        self.word_var.set("")
        self.state_used = set()
        self.state_wrong = 0
        self.canvas = None
        self.tcp.send({"type": "rematch"})
        self.rematch_btn.configure(state="disabled")

    # ---------------- DISCONNECT ----------------
    def disconnect(self):
        try:
            self.tcp.close()
        except:
            pass

        try:
            if self.udp:
                self.udp.stop()
        except:
            pass

        self.connected = False
        self.build_login()
