#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""منطق لعبة DanZ Memory، منفصل عن الواجهة عشان يتختبر من غير شاشة."""

import random

MIN_SOUNDS = 2
MAX_SOUNDS = 10
MAX_ADD = 5
REPEATS = 3
WIN_LENGTH = 1000

# مفاتيح الصف الأوسط بالترتيب: A S D F G H J K L ;
KEY_LABELS = ["A", "S", "D", "F", "G", "H", "J", "K", "L", ";"]
KEY_NAMES = ["a", "s", "d", "f", "g", "h", "j", "k", "l", "semicolon"]

# أكواد المفاتيح الفيزيائية (X11) عشان اللعبة تشتغل حتى لو لغة الكيبورد عربي
KEYCODES = {38: 0, 39: 1, 40: 2, 41: 3, 42: 4, 43: 5, 44: 6, 45: 7, 46: 8, 47: 9}

# حالات يرجعها press()
OK = "ok"            # صح، كمّل
ROUND = "round"      # كمّل التسلسل كله صح واتزاد
WRONG = "wrong"      # غلط، خلصت اللعبة
IGNORED = "ignored"  # مفتاح مش من مفاتيح اللعبة


def index_from_keycode(code):
    """رقم الصوت من كود المفتاح الفيزيائي، أو None."""
    return KEYCODES.get(code)


def index_from_keyname(name):
    """رقم الصوت من اسم المفتاح (a, s, ... semicolon)، أو None."""
    try:
        return KEY_NAMES.index(name)
    except ValueError:
        return None


class Game:
    """لعبة واحدة. التسلسل بيتزاد بعد كل دور ناجح."""

    def __init__(self, sounds, add=1, random_add=False, rng=None):
        if not MIN_SOUNDS <= int(sounds) <= MAX_SOUNDS:
            raise ValueError("عدد الأصوات لازم يكون من %d لـ %d" % (MIN_SOUNDS, MAX_SOUNDS))
        if not 1 <= int(add) <= MAX_ADD:
            raise ValueError("عدد الأصوات المضافة لازم يكون من 1 لـ %d" % MAX_ADD)
        self.sounds = int(sounds)
        self.add = int(add)
        self.random_add = bool(random_add)
        self.rng = rng or random.Random()
        self.sequence = []
        self.position = 0
        self.repeats_left = REPEATS
        self.finished = False
        self.won = False
        self.rounds_done = 0
        self.best_length = 0

    # ---------- اللعب ----------

    def start(self):
        """يبدأ اللعبة بصوت واحد ويرجّع التسلسل."""
        self.sequence = [self._pick()]
        self.position = 0
        self.finished = False
        self.won = False
        self.rounds_done = 0
        self.best_length = 0
        return list(self.sequence)

    def _pick(self):
        return self.rng.randrange(self.sounds)

    def _extend(self):
        n = self.rng.randint(1, MAX_ADD) if self.random_add else self.add
        for _ in range(n):
            self.sequence.append(self._pick())

    def press(self, index):
        """اللاعب دوس على مفتاح صوت. يرجّع حالة من OK/ROUND/WRONG/IGNORED."""
        if self.finished:
            return WRONG
        if index is None or not 0 <= index < self.sounds:
            return IGNORED
        if index != self.sequence[self.position]:
            self.finished = True
            self.won = False
            return WRONG
        self.position += 1
        if self.position < len(self.sequence):
            return OK
        # خلّص الدور
        self.rounds_done += 1
        self.best_length = max(self.best_length, len(self.sequence))
        if len(self.sequence) >= WIN_LENGTH:
            self.finished = True
            self.won = True
            return ROUND
        self._extend()
        self.position = 0
        return ROUND

    def use_repeat(self):
        """يستهلك محاولة إعادة. يرجّع True لو مسموح."""
        if self.finished or self.repeats_left <= 0:
            return False
        self.repeats_left -= 1
        return True

    # ---------- معلومات ----------

    @property
    def length(self):
        return len(self.sequence)

    @property
    def score(self):
        """أطول تسلسل كمّله اللاعب صح."""
        return self.best_length

    @property
    def key_hint(self):
        """أسماء المفاتيح المتاحة في اللعبة دي، مثال: A, S, D"""
        return ", ".join(KEY_LABELS[: self.sounds])
