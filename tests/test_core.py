#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اختبار منطق اللعبة والأصوات من غير واجهة رسومية.

التشغيل:  python3 tests/test_core.py
"""

import os
import random
import stat
import sys
import tempfile
import time
import unittest

APP = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, APP)

import danz_audio  # noqa: E402
import danz_core  # noqa: E402

SOUNDS = os.path.join(APP, "sounds")


class FakeRng:
    """مولّد أرقام ثابت للاختبار."""

    def __init__(self, values):
        self.values = list(values)
        self.i = 0

    def randrange(self, n):
        v = self.values[self.i % len(self.values)]
        self.i += 1
        return v % n

    def randint(self, a, b):
        return a + (self.randrange(b - a + 1))


class TestKeys(unittest.TestCase):
    def test_key_names(self):
        for i, name in enumerate(danz_core.KEY_NAMES):
            self.assertEqual(danz_core.index_from_keyname(name), i)
        self.assertEqual(danz_core.index_from_keyname("semicolon"), 9)
        self.assertIsNone(danz_core.index_from_keyname("q"))

    def test_keycodes_home_row(self):
        # A S D F G H J K L ; = 38..47 (نفس الأكواد مع أي لغة كيبورد)
        for code in range(38, 48):
            self.assertEqual(danz_core.index_from_keycode(code), code - 38)
        self.assertIsNone(danz_core.index_from_keycode(24))  # Q

    def test_key_hint(self):
        g = danz_core.Game(3)
        self.assertEqual(g.key_hint, "A, S, D")


class TestGame(unittest.TestCase):
    def test_bad_sound_count(self):
        with self.assertRaises(ValueError):
            danz_core.Game(1)
        with self.assertRaises(ValueError):
            danz_core.Game(11)
        with self.assertRaises(ValueError):
            danz_core.Game(4, add=6)

    def test_start_one_sound(self):
        g = danz_core.Game(3, rng=FakeRng([2]))
        seq = g.start()
        self.assertEqual(seq, [2])
        self.assertEqual(g.length, 1)
        self.assertEqual(g.repeats_left, 3)

    def test_sequence_stays_in_range(self):
        g = danz_core.Game(2, add=5, rng=random.Random(7))
        g.start()
        for _ in range(20):
            self.assertTrue(all(0 <= s < 2 for s in g.sequence))
            for s in list(g.sequence):
                g.press(s)
            if g.finished:
                break

    def test_correct_answer_advances(self):
        g = danz_core.Game(3, add=1, rng=FakeRng([0, 1, 2]))
        g.start()
        self.assertEqual(g.press(0), danz_core.ROUND)  # كمّل التسلسل -> يزيد 1
        self.assertEqual(g.length, 2)
        self.assertEqual(g.sequence, [0, 1])
        self.assertEqual(g.position, 0)
        self.assertEqual(g.press(0), danz_core.OK)
        self.assertEqual(g.press(1), danz_core.ROUND)
        self.assertEqual(g.length, 3)

    def test_add_per_turn(self):
        g = danz_core.Game(5, add=3, rng=random.Random(3))
        g.start()
        self.assertEqual(g.length, 1)
        for s in list(g.sequence):
            g.press(s)
        self.assertEqual(g.length, 4)
        for s in list(g.sequence):
            g.press(s)
        self.assertEqual(g.length, 7)
        self.assertEqual(g.rounds_done, 2)

    def test_random_add(self):
        g = danz_core.Game(5, add=1, random_add=True, rng=random.Random(11))
        g.start()
        for _ in range(10):
            before = g.length
            for s in list(g.sequence):
                g.press(s)
            self.assertTrue(1 <= g.length - before <= danz_core.MAX_ADD)

    def test_wrong_answer_ends_game(self):
        g = danz_core.Game(3, rng=FakeRng([0, 1]))
        g.start()          # التسلسل [0]
        for s in list(g.sequence):
            g.press(s)     # يبقى [0, 1]
        self.assertFalse(g.finished)
        self.assertEqual(g.press(2), danz_core.WRONG)
        self.assertTrue(g.finished)
        self.assertFalse(g.won)
        self.assertEqual(g.score, 1)

    def test_key_outside_game_is_ignored(self):
        g = danz_core.Game(3, rng=FakeRng([0]))
        g.start()
        self.assertEqual(g.press(7), danz_core.IGNORED)
        self.assertFalse(g.finished)

    def test_repeats_three_times(self):
        g = danz_core.Game(3, rng=FakeRng([0]))
        g.start()
        self.assertTrue(g.use_repeat())
        self.assertTrue(g.use_repeat())
        self.assertTrue(g.use_repeat())
        self.assertFalse(g.use_repeat())
        self.assertEqual(g.repeats_left, 0)

    def test_win_at_1000(self):
        g = danz_core.Game(4, add=5, rng=random.Random(5))
        g.start()
        guard = 0
        while not g.finished and guard < 2000:
            guard += 1
            for s in list(g.sequence):
                g.press(s)
        self.assertTrue(g.won)
        self.assertGreaterEqual(g.length, danz_core.WIN_LENGTH)

    def test_perfect_game_playthrough(self):
        """لاعب مثالي يقرأ التسلسل ويرد عليه: لازم يوصل ٥٠ نغمة."""
        g = danz_core.Game(6, add=2, rng=random.Random(1))
        g.start()
        while not g.finished and g.length < 50:
            for s in list(g.sequence):
                self.assertIn(g.press(s), (danz_core.OK, danz_core.ROUND))
        self.assertFalse(g.finished)
        self.assertEqual(g.length, 51)


class TestSounds(unittest.TestCase):
    def test_all_wav_files_present_and_valid(self):
        import wave
        names = ["m%d" % i for i in range(1, 11)] + ["remember", "noremember"]
        for name in names:
            path = os.path.join(SOUNDS, name + ".wav")
            self.assertTrue(os.path.exists(path), path)
            with wave.open(path, "rb") as w:
                self.assertGreater(w.getnframes(), 0)
                self.assertIn(w.getframerate(), (11025, 22050, 44100))

    def test_player_order_and_gap(self):
        """التسلسل بيتشغّل بالترتيب وبمسافة بين النغمات."""
        tmp = tempfile.mkdtemp()
        log = os.path.join(tmp, "log.txt")
        fake = os.path.join(tmp, "paplay")
        with open(fake, "w") as f:
            f.write("#!/bin/sh\n")
            f.write("printf '%%s %%s\\n' \"$1\" \"$(date +%%s%%N)\" >> %s\n" % log)
            f.write("exit 0\n")
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = tmp + os.pathsep + old_path
        try:
            self.assertEqual(danz_audio.available_player(), "paplay")
            player = danz_audio.AudioPlayer(SOUNDS, gap=0.15)
            done = []
            player.play(["m3", "m1", "m2"], on_finished=lambda: done.append(True))
            deadline = time.time() + 10
            while not done and time.time() < deadline:
                time.sleep(0.02)
            self.assertTrue(done, "callback never fired")
            with open(log) as f:
                rows = [ln.split() for ln in f if ln.strip()]
            names = [os.path.basename(r[0]) for r in rows]
            self.assertEqual(names, ["m3.wav", "m1.wav", "m2.wav"])
            stamps = [int(r[1]) for r in rows]
            for a, b in zip(stamps, stamps[1:]):
                self.assertGreaterEqual((b - a) / 1e9, 0.12)
        finally:
            os.environ["PATH"] = old_path

    def test_audio_queue_serialises_requests(self):
        tmp = tempfile.mkdtemp()
        log = os.path.join(tmp, "log.txt")
        fake = os.path.join(tmp, "paplay")
        with open(fake, "w") as f:
            f.write("#!/bin/sh\nprintf '%%s\\n' \"$1\" >> %s\nexit 0\n" % log)
        os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = tmp + os.pathsep + old_path
        try:
            player = danz_audio.AudioPlayer(SOUNDS, gap=0.0)
            player.play(["m1"])
            player.play(["m2"])
            player.play(["m4"])
            deadline = time.time() + 10
            while time.time() < deadline:
                if os.path.exists(log):
                    with open(log) as f:
                        if len(f.read().split()) >= 3:
                            break
                time.sleep(0.02)
            with open(log) as f:
                got = [os.path.basename(x) for x in f.read().split()]
            self.assertEqual(got, ["m1.wav", "m2.wav", "m4.wav"])
        finally:
            os.environ["PATH"] = old_path


if __name__ == "__main__":
    unittest.main(verbosity=2)
