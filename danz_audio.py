#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تشغيل الأصوات والنطق العربي.

الصوت: paplay أو pw-play أو gst-launch-1.0 أو aplay (أول واحد موجود).
النطق: spd-say بالعربي، ولو مش موجود espeak-ng.
كل حاجة بتشتغل في ثريد واحد وبالترتيب، عشان النغمات ما تتداخلش مع الكلام.
"""

import os
import queue
import shutil
import subprocess
import threading
import time

DEVNULL = subprocess.DEVNULL


def _uri(path):
    from urllib.request import pathname2url
    return "file:" + pathname2url(os.path.abspath(path))


def _player_commands(path):
    """أوامر تشغيل الصوت المتاحة على الجهاز، بالترتيب."""
    cmds = []
    if shutil.which("paplay"):
        cmds.append(["paplay", path])
    if shutil.which("pw-play"):
        cmds.append(["pw-play", path])
    if shutil.which("gst-launch-1.0"):
        cmds.append(["gst-launch-1.0", "-q", "playbin", "uri=" + _uri(path)])
    if shutil.which("aplay"):
        cmds.append(["aplay", "-q", path])
    return cmds


def available_player():
    for name in ("paplay", "pw-play", "gst-launch-1.0", "aplay"):
        if shutil.which(name):
            return name
    return None


def speech_command():
    if shutil.which("spd-say"):
        return "spd-say"
    if shutil.which("espeak-ng"):
        return "espeak-ng"
    return None


class AudioPlayer:
    """طابور واحد للكلام والنغمات: كل عنصر بيخلص قبل اللي بعده."""

    def __init__(self, sounds_dir, gap=0.18):
        self.sounds_dir = sounds_dir
        self.gap = gap
        self._queue = queue.Queue()
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    # ---------- الواجهة ----------

    def path_of(self, name):
        return os.path.join(self.sounds_dir, name + ".wav")

    def play(self, names, on_finished=None):
        """يشغّل قائمة أصوات بالترتيب، وبعدها ينده on_finished."""
        self._queue.put(("audio", list(names), on_finished))

    def play_one(self, name, on_finished=None):
        self.play([name], on_finished)

    def say(self, text, on_finished=None):
        """ينطق نص في نفس الطابور (بعد أي صوت قبله)."""
        self._queue.put(("speak", text, on_finished))

    def clear(self):
        """يلغي كل اللي لسه في الطابور."""
        try:
            while True:
                self._queue.get_nowait()
        except queue.Empty:
            pass

    # ---------- التنفيذ ----------

    def _worker(self):
        while True:
            kind, payload, on_finished = self._queue.get()
            try:
                if kind == "audio":
                    self._play_list(payload)
                elif kind == "speak":
                    speak(payload, wait=True)
            except Exception:
                pass
            if on_finished is not None:
                try:
                    on_finished()
                except Exception:
                    pass

    def _play_list(self, names):
        for i, name in enumerate(names):
            if i:
                time.sleep(self.gap)
            self._play_file(self.path_of(name))

    def _play_file(self, path):
        if not os.path.exists(path):
            return False
        for cmd in _player_commands(path):
            try:
                res = subprocess.run(cmd, stdout=DEVNULL, stderr=DEVNULL, timeout=60)
                if res.returncode == 0:
                    return True
            except Exception:
                continue
        return False


def speak(text, wait=False, lang="ar"):
    """ينطق نص عربي (من غير ما يعطّل الواجهة لو wait=False)."""
    if not text:
        return
    exe = speech_command()
    if exe is None:
        return
    if exe == "spd-say":
        cmd = ["spd-say", "-l", lang] + (["-w"] if wait else []) + [text]
    else:
        cmd = ["espeak-ng", "-v", lang, text]
    try:
        if wait:
            subprocess.run(cmd, stdout=DEVNULL, stderr=DEVNULL, timeout=120)
        else:
            subprocess.Popen(cmd, stdout=DEVNULL, stderr=DEVNULL)
    except Exception:
        pass


def stop_speech():
    """يوقف أي نطق شغال."""
    if shutil.which("spd-say"):
        try:
            subprocess.run(["spd-say", "-C"], stdout=DEVNULL, stderr=DEVNULL, timeout=10)
        except Exception:
            pass
