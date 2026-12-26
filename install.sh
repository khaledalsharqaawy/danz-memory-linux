#!/usr/bin/env bash
# تسطيب DanZ Memory للمستخدم الحالي — من غير روت.
# الاستخدام:
#   ./install.sh                 # يثبّت في ~/.local
#   ./install.sh --prefix=DIR    # يثبّت في مكان تاني
#   ./install.sh --uninstall     # يشيل اللعبة
set -eu

PREFIX="${PREFIX:-$HOME/.local}"
DO_UNINSTALL=0

for arg in "$@"; do
  case "$arg" in
    --uninstall) DO_UNINSTALL=1 ;;
    --prefix=*) PREFIX="${arg#--prefix=}" ;;
    -h|--help)
      echo "الاستخدام: ./install.sh [--prefix=DIR] [--uninstall]"
      exit 0
      ;;
    *) echo "خيار غير معروف: $arg"; exit 2 ;;
  esac
done

HERE="$(cd "$(dirname "$0")" && pwd)"
APPDIR="$PREFIX/share/danz-memory"
BINDIR="$PREFIX/bin"
DESKTOPDIR="$PREFIX/share/applications"
ICONDIR="$PREFIX/share/icons/hicolor/scalable/apps"
LAUNCHER="$BINDIR/danz-memory"

if [ "$DO_UNINSTALL" = "1" ]; then
  rm -rf "$APPDIR"
  rm -f "$LAUNCHER" "$DESKTOPDIR/danz-memory.desktop" "$ICONDIR/danz-memory.svg"
  echo "تم شيل اللعبة من: $PREFIX"
  exit 0
fi

echo "== تسطيب DanZ Memory في: $PREFIX =="

# ---------- فحص المتطلبات ----------
if ! command -v python3 >/dev/null 2>&1; then
  echo "مشكلة: python3 مش موجود. ثبّته الأول: sudo apt install python3"
  exit 1
fi

if python3 -c "import gi; gi.require_version('Gtk','3.0'); from gi.repository import Gtk" 2>/dev/null; then
  echo "  تمام: GTK3 (python3-gi) موجود"
else
  echo "  تحذير: python3-gi أو GTK3 مش موجود."
  echo "         ثبّتهم بأمر فيه روت: sudo apt install python3-gi gir1.2-gtk-3.0"
fi

PLAYER=""
for p in paplay pw-play gst-launch-1.0 aplay; do
  if command -v "$p" >/dev/null 2>&1; then PLAYER="$p"; break; fi
done
if [ -n "$PLAYER" ]; then
  echo "  تمام: مشغّل الصوت: $PLAYER"
else
  echo "  تحذير: مفيش مشغّل صوت. ثبّت واحد: sudo apt install pulseaudio-utils"
fi

if command -v spd-say >/dev/null 2>&1; then
  echo "  تمام: النطق العربي (spd-say) موجود"
else
  echo "  تحذير: spd-say مش موجود، فالرسائل المنطوقة مش هتشتغل."
  echo "         ثبّته بأمر فيه روت: sudo apt install speech-dispatcher"
fi

# ---------- نسخ الملفات ----------
mkdir -p "$APPDIR" "$BINDIR" "$DESKTOPDIR" "$ICONDIR"
cp "$HERE/danz_memory.py" "$HERE/danz_core.py" "$HERE/danz_audio.py" "$HERE/README.md" "$APPDIR/"
rm -rf "$APPDIR/sounds"
cp -r "$HERE/sounds" "$APPDIR/sounds"

cat > "$LAUNCHER" <<LAUNCH
#!/bin/sh
exec python3 "$APPDIR/danz_memory.py" "\$@"
LAUNCH
chmod +x "$LAUNCHER"

sed "s|^Exec=.*|Exec=$LAUNCHER|" "$HERE/danz-memory.desktop" > "$DESKTOPDIR/danz-memory.desktop"
cp "$HERE/danz-memory.svg" "$ICONDIR/danz-memory.svg"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$DESKTOPDIR" >/dev/null 2>&1 || true

echo
echo "== فحص الملفات الصوتية =="
python3 "$APPDIR/danz_memory.py" --check || true

echo
echo "== خلص التسطيب =="
echo "شغّل اللعبة من: $LAUNCHER"
echo "أو من قائمة التطبيقات: دان زد ميموري"
case ":$PATH:" in
  *":$BINDIR:"*) ;;
  *) echo "ملاحظة: $BINDIR مش في الـ PATH، فاستخدم المسار الكامل اللي فوق." ;;
esac
