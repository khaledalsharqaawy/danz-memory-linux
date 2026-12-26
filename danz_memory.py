#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DanZ Memory — نسخة لينكس (GTK3) من لعبة الذاكرة الصوتية للمكفوفين.

منطق اللعبة زي الأصل: تختار عدد الأصوات من ٢ لـ١٠، أو وضع تدريب.
بعد كده تختار عدد الأصوات اللي تتضاف بعد كل دور (١ لـ٥، أو عشوائي).
التسلسل بيتشغّل، وترد بمفاتيح الصف الأوسط A S D F G H J K L ;
مسافة = إعادة التسلسل (٣ مرات)، Esc = خروج.
"""

import os
import sys

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GLib, Gtk  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))

import danz_audio  # noqa: E402
import danz_core  # noqa: E402

APP_NAME = "دان زد ميموري"
APP_DIR = os.path.dirname(os.path.realpath(__file__))
SOUNDS_DIR = os.environ.get("DANZ_SOUNDS_DIR", os.path.join(APP_DIR, "sounds"))
SOUND_NAMES = ["m%d" % i for i in range(1, 11)]

# مفاتيح فيزيائية (X11) عشان اللعبة تشتغل مع أي لغة كيبورد
KEYCODE_EXIT = 9
KEYCODE_SPACE = 65
KEYCODE_NEW = 95  # F11


def a11y(widget, name=None, description=None):
    """اسم ووصف يقرأهم أوركا."""
    acc = widget.get_accessible()
    if acc is None:
        return
    if name:
        acc.set_name(name)
    if description:
        acc.set_description(description)
    return widget


class DanzMemoryApp:
    def __init__(self):
        self.audio = danz_audio.AudioPlayer(SOUNDS_DIR)
        self.game = None
        self.chosen_sounds = 3
        self.chosen_add = 1
        self.chosen_random = False
        self.playing = False  # التسلسل بيتشغّل دلوقتي
        self._wait_warned = False

        self.win = Gtk.Window(title=APP_NAME)
        self.win.set_default_size(900, 700)
        self.win.set_border_width(16)
        self.win.connect("destroy", self.on_quit)
        self.win.connect("delete-event", self.on_delete)

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.win.add(self.root)
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.NONE)
        self.root.pack_start(self.stack, True, True, 0)

        self.status = Gtk.Label(label="")
        self.status.set_xalign(0)
        self.status.set_line_wrap(True)
        a11y(self.status, "الحالة", "آخر رسالة من اللعبة")

        self.add_page(self.build_start_screen(), "start")
        self.add_page(self.build_add_screen(), "add")
        self.add_page(self.build_game_screen(), "game")
        self.add_page(self.build_practice_screen(), "practice")
        self.add_page(self.build_over_screen(), "over")
        self.root.pack_start(self.status, False, False, 0)

        # استقبال المفاتيح: على الشباك، وعلى كل زرار كمان عشان مسافة
        # تفضل للإعادة مش لتفعيل الزرار اللي عليه التركيز
        self.win.connect("key-press-event", self.on_key_event)
        self.wire_keys(self.root)

        self.show_screen("start")
        self.win.show_all()
        self.game_repeat_btn.show()
        self.over_label.hide()

    # ---------- الشاشات ----------

    def add_page(self, widget, name):
        """يحط الشاشة جوه تمرير عشان تشتغل على أي مقاس شاشة."""
        sw = Gtk.ScrolledWindow()
        sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        sw.set_border_width(4)
        sw.add(widget)
        self.stack.add_named(sw, name)

    def page(self, title_text, hint_text):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        title = Gtk.Label()
        title.set_markup("<b><big>%s</big></b>" % GLib.markup_escape_text(title_text))
        title.set_xalign(0)
        a11y(title, title_text)
        box.pack_start(title, False, False, 0)
        hint = Gtk.Label(label=hint_text)
        hint.set_xalign(0)
        hint.set_line_wrap(True)
        a11y(hint, hint_text)
        box.pack_start(hint, False, False, 0)
        return box

    def build_start_screen(self):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        inner = self.page(
            APP_NAME,
            "اختر وضع التدريب أو لعبة من ٢ لـ ١٠ أصوات. "
            "استخدم سهم فوق وسهم تحت للاختيار، و Enter للمتابعة.",
        )
        outer.pack_start(inner, False, False, 0)

        self.start_radios = []
        group = None
        for i in range(danz_core.MIN_SOUNDS, danz_core.MAX_SOUNDS + 1):
            label = "لعبة بـ %d أصوات (مفاتيح %s)" % (
                i, " ".join(danz_core.KEY_LABELS[:i])
            )
            rb = Gtk.RadioButton.new_with_label_from_widget(group, label)
            group = group or rb
            if i == self.chosen_sounds:
                rb.set_active(True)
            rb.connect("toggled", self.on_start_choice, i)
            a11y(rb, label)
            self.start_radios.append(rb)
            outer.pack_start(rb, False, False, 0)

        rb = Gtk.RadioButton.new_with_label_from_widget(group, "وضع التدريب")
        rb.connect("toggled", self.on_start_choice, 0)
        a11y(rb, "وضع التدريب", "تسمع كل الأصوات وتتعلمها")
        self.practice_radio = rb
        outer.pack_start(rb, False, False, 0)

        self.start_next = Gtk.Button(label="التالي")
        self.start_next.connect("clicked", self.on_start_next)
        a11y(self.start_next, "التالي", "Enter")
        outer.pack_start(self.start_next, False, False, 0)
        return outer

    def build_add_screen(self):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        inner = self.page(
            "عدد الأصوات اللي تتضاف بعد كل دور",
            "الافتراضي ١، وأقصى حاجة ٥، أو خليها عشوائي طوال اللعبة. "
            "Enter على زرار ابدأ اللعبة.",
        )
        outer.pack_start(inner, False, False, 0)

        self.add_radios = []
        group = None
        for n in range(1, danz_core.MAX_ADD + 1):
            label = "%d" % n if n > 1 else "١ (الافتراضي)"
            rb = Gtk.RadioButton.new_with_label_from_widget(group, label)
            group = group or rb
            if n == self.chosen_add:
                rb.set_active(True)
            rb.connect("toggled", self.on_add_choice, n, False)
            a11y(rb, label)
            self.add_radios.append(rb)
            outer.pack_start(rb, False, False, 0)

        rb = Gtk.RadioButton.new_with_label_from_widget(group, "عشوائي")
        rb.connect("toggled", self.on_add_choice, 0, True)
        a11y(rb, "عشوائي", "اللعبة تختار من ١ لـ ٥ كل دور")
        self.add_random_radio = rb
        outer.pack_start(rb, False, False, 0)

        self.add_start = Gtk.Button(label="ابدأ اللعبة")
        self.add_start.connect("clicked", lambda *_: self.start_game())
        a11y(self.add_start, "ابدأ اللعبة")
        outer.pack_start(self.add_start, False, False, 0)

        back = Gtk.Button(label="رجوع للقائمة")
        back.connect("clicked", lambda *_: self.show_screen("start"))
        a11y(back, "رجوع للقائمة")
        outer.pack_start(back, False, False, 0)
        return outer

    def build_game_screen(self):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        inner = self.page(
            "اللعبة",
            "استمع للتسلسل، وبعد كده رد بنفس الترتيب على المفاتيح. "
            "مسافة = إعادة التسلسل، Esc = خروج.",
        )
        outer.pack_start(inner, False, False, 0)

        self.game_level = Gtk.Label(label="")
        self.game_level.set_xalign(0)
        a11y(self.game_level, "المستوى")
        outer.pack_start(self.game_level, False, False, 0)

        self.game_keys = Gtk.Label(label="")
        self.game_keys.set_xalign(0)
        self.game_keys.set_line_wrap(True)
        a11y(self.game_keys, "المفاتيح")
        outer.pack_start(self.game_keys, False, False, 0)

        self.game_repeats = Gtk.Label(label="")
        self.game_repeats.set_xalign(0)
        a11y(self.game_repeats, "محاولات الإعادة")
        outer.pack_start(self.game_repeats, False, False, 0)

        self.game_repeat_btn = Gtk.Button(label="إعادة التسلسل (مسافة)")
        self.game_repeat_btn.connect("clicked", lambda *_: self.do_repeat())
        a11y(self.game_repeat_btn, "إعادة التسلسل", "مسافة")
        outer.pack_start(self.game_repeat_btn, False, False, 0)

        new_btn = Gtk.Button(label="لعبة جديدة")
        new_btn.connect("clicked", lambda *_: self.show_screen("start"))
        a11y(new_btn, "لعبة جديدة", "يرجعك لشاشة البداية")
        outer.pack_start(new_btn, False, False, 0)

        quit_btn = Gtk.Button(label="خروج (Esc)")
        quit_btn.connect("clicked", lambda *_: self.quit())
        a11y(quit_btn, "خروج", "Esc")
        outer.pack_start(quit_btn, False, False, 0)

        self.game_new_btn = new_btn
        return outer

    def build_practice_screen(self):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        inner = self.page(
            "وضع التدريب",
            "دوس على أي مفتاح من A لـ ; تسمع الصوت بتاعه، أو استخدم الأزرار. "
            "Esc = خروج.",
        )
        outer.pack_start(inner, False, False, 0)

        grid = Gtk.Grid(row_spacing=6, column_spacing=6)
        self.practice_buttons = []
        for i, label in enumerate(danz_core.KEY_LABELS):
            btn = Gtk.Button(label="الصوت %d — مفتاح %s" % (i + 1, label))
            btn.connect("clicked", self.on_practice_click, i)
            a11y(btn, "الصوت %d" % (i + 1), "مفتاح %s" % label)
            grid.attach(btn, i % 2, i // 2, 1, 1)
            self.practice_buttons.append(btn)
        outer.pack_start(grid, False, False, 0)

        back = Gtk.Button(label="رجوع للقائمة")
        back.connect("clicked", lambda *_: self.show_screen("start"))
        a11y(back, "رجوع للقائمة")
        outer.pack_start(back, False, False, 0)
        return outer

    def build_over_screen(self):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        inner = self.page("انتهت اللعبة", "مسافة = تلعب تاني، Esc = خروج.")
        outer.pack_start(inner, False, False, 0)

        self.over_label = Gtk.Label(label="")
        self.over_label.set_xalign(0)
        self.over_label.set_line_wrap(True)
        a11y(self.over_label, "النتيجة")
        outer.pack_start(self.over_label, False, False, 0)

        again = Gtk.Button(label="العب تاني (مسافة)")
        again.connect("clicked", lambda *_: self.restart())
        a11y(again, "العب تاني", "مسافة")
        outer.pack_start(again, False, False, 0)
        self.over_again_btn = again

        menu = Gtk.Button(label="القائمة الرئيسية")
        menu.connect("clicked", lambda *_: self.show_screen("start"))
        a11y(menu, "القائمة الرئيسية")
        outer.pack_start(menu, False, False, 0)
        return outer

    # ---------- التنقل ----------

    def show_screen(self, name):
        self.audio.clear()
        self.stack.set_visible_child_name(name)
        if name == "start":
            self.game = None
            self.playing = False
            self.start_next.grab_focus()
            self.announce(
                "دان زد ميموري. اختر وضع التدريب أو لعبة من ٢ لـ ١٠ أصوات. "
                "سهم فوق وتحت للاختيار، و Enter للمتابعة."
            )
        elif name == "add":
            self.add_start.grab_focus()
            self.announce(
                "كم صوت يتضاف بعد كل دور؟ الافتراضي ١، وأقصى حاجة ٥، أو عشوائي."
            )
        elif name == "game":
            self.game_new_btn.grab_focus()
        elif name == "practice":
            self.practice_buttons[0].grab_focus()
            self.announce(
                "وضع التدريب. دوس على المفاتيح من A لـ ; تسمع كل صوت. "
                "الترتيب: %s." % ", ".join(danz_core.KEY_LABELS)
            )
        elif name == "over":
            self.over_again_btn.grab_focus()

    def announce(self, text):
        """يكتب الرسالة في الواجهة وينطقها."""
        self.status.set_text(text)
        self.audio.say(text)

    # ---------- سير اللعبة ----------

    def on_start_choice(self, rb, value):
        if rb.get_active() and value:
            self.chosen_sounds = value

    def on_start_next(self, *_):
        if self.practice_radio.get_active():
            self.show_screen("practice")
        else:
            self.show_screen("add")

    def on_add_choice(self, rb, n, is_random):
        if not rb.get_active():
            return
        self.chosen_random = is_random
        if not is_random:
            self.chosen_add = n

    def start_game(self):
        self.game = danz_core.Game(self.chosen_sounds, self.chosen_add, self.chosen_random)
        self.game.start()
        self.playing = False
        self._wait_warned = False
        self.stack.set_visible_child_name("game")
        self.update_game_labels()
        self.begin_sequence(first=True)

    def restart(self):
        self.start_game()

    def update_game_labels(self):
        g = self.game
        self.game_level.set_text("المستوى: %d نغمة" % g.length)
        self.game_keys.set_text(
            "المفاتيح المتاحة: %s" % " ".join(danz_core.KEY_LABELS[: g.sounds])
        )
        if g.repeats_left > 0:
            self.game_repeats.set_text("محاولات الإعادة الباقية: %d" % g.repeats_left)
            self.game_repeat_btn.show()
        else:
            self.game_repeats.set_text("مفيش محاولات إعادة تانية")
            self.game_repeat_btn.hide()

    def begin_sequence(self, first=False, cue=None):
        g = self.game
        self.playing = True
        self._wait_warned = False
        self.update_game_labels()
        if cue is None:
            cue = "%s %d نغمة." % (
                "استمع للتسلسل." if first else "استمع للتسلسل الجديد.",
                g.length,
            )
        self.status.set_text(cue)
        self.audio.say(cue)
        names = [SOUND_NAMES[i] for i in g.sequence]
        self.audio.play(names, on_finished=lambda: GLib.idle_add(self.on_sequence_done))
        self.audio.say("دورك.")

    def on_sequence_done(self):
        self.playing = False
        return False

    def handle_answer(self, index):
        g = self.game
        if g is None or g.finished:
            return
        if index >= g.sounds:
            self.audio.say(
                "المفتاح ده مش مستخدم في اللعبة. المفاتيح: %s."
                % " ".join(danz_core.KEY_LABELS[: g.sounds])
            )
            return
        if self.playing:
            if not self._wait_warned:
                self._wait_warned = True
                self.audio.say("استنى التسلسل يخلص.")
            return
        result = g.press(index)
        if result == danz_core.IGNORED:
            return
        self.update_game_labels()
        if result == danz_core.OK:
            return
        if result == danz_core.ROUND:
            if g.won:
                self.finish(True)
                return
            self.audio.play_one("remember")
            self.audio.say("تمام. المستوى بقى %d نغمة." % g.length)
            self.begin_sequence()
            return
        self.finish(False)

    def do_repeat(self):
        g = self.game
        if g is None or g.finished:
            return
        if self.playing:
            if not self._wait_warned:
                self._wait_warned = True
                self.audio.say("استنى التسلسل يخلص.")
            return
        if not g.use_repeat():
            self.audio.say("مفيش محاولات إعادة تانية.")
            return
        self.update_game_labels()
        if g.repeats_left > 0:
            cue = "إعادة التسلسل. باقي %d إعادة." % g.repeats_left
        else:
            cue = "إعادة التسلسل. دي آخر إعادة."
        self.begin_sequence(cue=cue)

    def finish(self, won):
        g = self.game
        self.playing = False
        if won:
            self.audio.play_one("remember")
            text = "مبروك! وصلت لألف نغمة. خلّصت اللعبة."
        else:
            self.audio.play_one("noremember")
            text = "غلط. نتيجتك %d نغمة." % g.score
        self.audio.say(text)
        self.over_label.set_text(text)
        self.status.set_text(text)
        self.stack.set_visible_child_name("over")
        self.over_again_btn.grab_focus()

    # ---------- التدريب ----------

    def on_practice_click(self, _btn, index):
        self.play_practice(index)

    def play_practice(self, index):
        if index is None or index >= len(SOUND_NAMES):
            return
        self.audio.clear()
        text = "الصوت %d، مفتاح %s" % (index + 1, danz_core.KEY_LABELS[index])
        self.status.set_text(text)
        self.audio.say(text)
        self.audio.play_one(SOUND_NAMES[index])

    # ---------- المفاتيح ----------

    def wire_keys(self, widget):
        """يربط معالج المفاتيح بكل زرار عشان المسافة تشتغل في أي مكان."""
        if isinstance(widget, Gtk.Button):
            widget.connect("key-press-event", self.on_key_event)
        if isinstance(widget, Gtk.Container):
            for child in widget.get_children():
                self.wire_keys(child)

    def on_key_event(self, _widget, event):
        keyval = event.keyval
        keycode = event.hardware_keycode
        screen = self.stack.get_visible_child_name()

        if keycode == KEYCODE_EXIT or keyval == Gdk.KEY_Escape:
            self.quit()
            return True

        index = danz_core.index_from_keycode(keycode)
        if index is None:
            name = (Gdk.keyval_name(keyval) or "").lower()
            index = danz_core.index_from_keyname(name)
        if index is not None:
            if screen == "game":
                self.handle_answer(index)
                return True
            if screen == "practice":
                self.play_practice(index)
                return True
            return False

        if keycode == KEYCODE_SPACE or keyval == Gdk.KEY_space:
            if screen == "game":
                self.do_repeat()
                return True
            if screen == "over":
                self.restart()
                return True
        return False

    # ---------- الخروج ----------

    def quit(self):
        danz_audio.stop_speech()
        self.audio.clear()
        Gtk.main_quit()

    def on_delete(self, *_args):
        self.quit()
        return False

    def on_quit(self, *_args):
        danz_audio.stop_speech()


def check_environment():
    """فحص سريع للملفات الصوتية والأدوات المتاحة (مفيد بعد التسطيب)."""
    ok = True
    for name in SOUND_NAMES + ["remember", "noremember"]:
        path = os.path.join(SOUNDS_DIR, name + ".wav")
        state = "موجود" if os.path.exists(path) else "ناقص"
        if not os.path.exists(path):
            ok = False
        print("%-12s %s" % (name + ".wav", state))
    player = danz_audio.available_player()
    speech = danz_audio.speech_command()
    print("مشغّل الصوت: %s" % (player or "مش موجود"))
    print("النطق: %s" % (speech or "مش موجود (spd-say/espeak-ng)"))
    if player is None:
        ok = False
    return 0 if ok else 1


def main():
    if "--check" in sys.argv:
        return check_environment()
    DanzMemoryApp()
    Gtk.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
