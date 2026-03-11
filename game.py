class DuelGame:
    def __init__(self, word: str, max_wrong: int = 6):
        self.word = word.upper().strip()
        self.max_wrong = max_wrong
        self.used = set()
        self.wrong = 0
        self.masked = self._mask_word()

    # Creeaza masca initiala
    def _mask_word(self):
        return "".join(["_" if c.isalpha() else c for c in self.word])

    # Procesare guess pentru o litera
    def guess(self, letter: str):
        letter = letter.upper()

        if not letter.isalpha() or len(letter) != 1:
            return

        if letter in self.used:
            return

        self.used.add(letter)

        if letter in self.word:
            new_mask = list(self.masked)
            for i, c in enumerate(self.word):
                if c == letter:
                    new_mask[i] = letter
            self.masked = "".join(new_mask)
        else:
            self.wrong += 1

    # Stare finala? pierdut sau castigat
    def is_finished(self):
        return self.wrong >= self.max_wrong or "_" not in self.masked

    def is_winner(self):
        return "_" not in self.masked

    def is_loser(self):
        return self.wrong >= self.max_wrong

    # Conversie catre dict transmis clientului
    def state(self):
        return {
            "masked": self.masked,
            "wrong": self.wrong,
            "max": self.max_wrong,
            "used": ",".join(sorted(self.used))
        }