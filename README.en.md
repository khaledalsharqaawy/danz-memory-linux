# DanZ Memory — Linux edition

[النسخة العربية](README.md)

The audio memory game DanZ Memory (originally from 2004, by Daniel Zingaro) on Linux, with the same game logic as the original and its original sounds.

The original game was for Windows, and this is the port we made for Linux: a full conversion from Windows to Linux, with the original version's logic and sounds kept as they are.

**By Khaled Alsharqaawy.**

## Requirements

- Ubuntu 24.04 or 26.04 (desktop), or any distribution with GTK3.
- `python3` and `python3-gi`, present by default in the Ubuntu desktop edition.
- A sound player: `paplay`, `pw-play`, `gst-launch-1.0` or `aplay` (one is enough, and it is usually there by default).
- `spd-say` for the spoken Arabic messages (it comes with speech-dispatcher, usually installed with Orca). Without it the game still runs, just without speech.

No root and no internet needed.

## Installation

Unpack the archive, then:

```bash
cd danz-memory
./install.sh
```

The script installs into `~/.local` and does the following:

- the program and the sounds in `~/.local/share/danz-memory`
- a run command in `~/.local/bin/danz-memory`
- an icon in the application menu named "DanZ Memory"

After installing, run it from the application menu, or from the terminal:

```bash
~/.local/bin/danz-memory
```

Other commands:

```bash
./install.sh --prefix=/home/you/apps     # another location
./install.sh --uninstall                 # remove the game
```

## Keys

| Key | Function |
| --- | --- |
| `A S D F G H J K L ;` | Answer the sequence, in order from the first sound to the last |
| Space | Replay the sequence (three times only, then the button disappears) |
| Esc | Quit |
| Tab / Shift+Tab | Move between the elements |
| Enter | Activate the focused button |
| Up / Down arrow | Choose in the first screen's lists |

The keys work by their physical code, so they work even when the keyboard layout is Arabic.

## How to play (as in the original)

1. **First screen**: choose "practice mode" or a game from 2 to 10 sounds. The number of sounds is the number of home-row keys used: 3 sounds means `A S D`.
2. **Practice mode**: every key from `A` to `;` plays its sound, and the game says its name.
3. **Second screen**: how many sounds are added after each round? From 1 to 5, or "random". The default is 1, as in the original.
4. The game plays a sequence that starts with one sound. Answer it in the same order. If your answer is right, a sound (or more) is added and the longer sequence is played, and so on.
5. If you make a mistake: the `noremember.wav` sound plays and your score is spoken. If you reach 1000 sounds: `remember.wav` plays and you have finished the game.

## A quick test

```bash
cd danz-memory
python3 tests/test_core.py        # 17 tests for the game logic and the sounds
python3 danz_memory.py --check    # checks the sounds, the sound player and the speech
```

## Troubleshooting

- **"python3-gi is missing"**: `sudo apt install python3-gi gir1.2-gtk-3.0`
- **No sound**: `sudo apt install pulseaudio-utils` (or `pipewire-bin`).
- **No Arabic speech**: `sudo apt install speech-dispatcher`, and if there is still no Arabic speech install `sudo apt install espeak-ng` (the game uses it when `spd-say` is missing).
- **The sounds lag a little**: only the first note takes a fraction of a second to open the sound player.
- **The game is not in the menu**: close the menu and open it again, or run it from `~/.local/bin/danz-memory`.

## Notes

- The sounds are the original files themselves: `m1` to `m10`, plus `remember` and `noremember`. The original had two files named `M7.wav` and `M8.wav` with a capital letter, and they were renamed to `m7.wav` and `m8.wav` so they work on any system.
- The whole interface is GTK3, every element has a readable name for Orca, and focus cycles with Tab.
- The code files: `danz_memory.py` (the interface), `danz_core.py` (the logic), `danz_audio.py` (sound and speech).

## License

All rights reserved to its author.
