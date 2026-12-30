# Bridge Commander: Remastered on the Pi 5

[Bridge Commander: Remastered](https://www.gamefront.com/games/bridge-commander/file/bridge-commander-remastered) by VonFrank is a mod with new ships, textures, sounds and scripts. Version 1.2 runs on the Pi 5 at 1280x1024, and a one-on-one battle was smooth enough to play with every graphics setting on HIGH.

It's set up as a second copy of the game, so your original game and saves aren't changed. This repository doesn't include any of the mod's files.

## Setup

Do the [main setup](../README.md#setup) first, including the video and cursor settings. The second copy picks them up.

1. Download the mod (1.78 GB) from the page above and leave it zipped in `~/Downloads`.
2. Close the game, open a terminal in this repository's folder, and run:

```bash
python3 remastered/setup-remastered.py
```

3. Start **Bridge Commander Remastered** from **Menu > Games**.

If the script can't tell which zip is the mod, add the zip's path to the end of the command.

[`setup-remastered.py`](../remastered/setup-remastered.py):

- copies `~/.wine-stbc` to `~/.wine-stbc-remastered` and only changes the copy
- replaces the copy's `data`, `scripts` and `sfx` folders with the mod's
- keeps your screen settings and starts with no saves
- lets the game use up to 4 GB of memory, which the mod's author recommends
- applies the stutter and zoom key fixes below
- adds a launcher and a menu entry

**What has been tested:** an earlier version of this script set up the copy that runs on the Pi. The two fixes were then applied there by hand and confirmed. Since they were added to the script, it has only been tested with stand-in files.

To remove the mod, delete the copy, its launcher and its menu entry. This also deletes any saves made in the Remastered copy:

```bash
rm -rf ~/.wine-stbc-remastered
rm ~/bin/stbc-remastered-launch.sh ~/.local/share/applications/stbc-remastered.desktop
```

## Fix: heavy stutter in battle

Wine 11.4 can't read the size of the Pi's graphics memory and assumes 128 MB. The mod's larger textures don't fit, so the game keeps reloading them. The log then fills with `Out of adapter memory`, at least 14,000 times in each slow run.

The setup script tells Wine to report 1 GB instead. To do it by hand, close the game and run:

```bash
WINEPREFIX=~/.wine-stbc-remastered wine reg add 'HKCU\Software\Wine\AppDefaults\stbc.exe\Direct3D' /v VideoMemorySize /d 1024 /f
```

Typical frame rates in the same battle, one Prometheus against one Kessok Heavy at 1280x1024:

| Graphics settings | Before | After |
| --- | --- | --- |
| Everything on HIGH | 5 to 6 fps | 19 fps |
| Master Graphic Quality MED, Texture Detail HIGH | 7 to 14 fps | 23 fps |
| Master Graphic Quality LOW | 23 fps | not retested |

If bigger battles stutter, try the second row's settings: set **Master Graphic Quality** to **MED** first, then **Texture Detail** to **HIGH**.

The original game's logs don't show this problem, so it doesn't need the setting.

To undo it:

```bash
WINEPREFIX=~/.wine-stbc-remastered wine reg delete 'HKCU\Software\Wine\AppDefaults\stbc.exe\Direct3D' /v VideoMemorySize /f
```

## Fix: zooming cancels the Destroy order

In the Remastered copy tested here, the `=` and `-` keys changed the ship's speed as well as zooming. Any manual speed change cancels orders given to the tactical officer, such as **Destroy**. In the original game, those two keys only zoom.

The setup script removes the speed part. If you installed the mod another way into `~/.wine-stbc-remastered`, close the game and run:

```bash
python3 remastered/fix-zoom-keys.py
```

With the fix, the Destroy order stayed on in the game.

The mouse wheel changes speed in both versions of the game, so it still cancels orders. To make it zoom instead, add `--wheel-zoom`. You then set speed with the number keys. This option hasn't been confirmed in the game.

`--undo` brings back the mod's own key settings, including the speed change on `=` and `-`.

## Widescreen doesn't work yet

At 1920x1080 the game closed after about 7 seconds, before drawing anything. The game's crash report points to its video player, Bink (`binkw32.dll`). A startup or menu video that doesn't work at that size is the main suspect, but the cause isn't known.

Stay at 1280x1024 for now. Work on this is paused.

## Limits reported by others

- The mod's author warns that Quick Battles with more than about 20 ships can crash.
- The author also says the Sovereign's quantum torpedoes can go silent after a story mission. Choosing the mission from **Mission Select** brings the sound back.
- Some players say saves made in the mod won't load. **Mission Select** lets you pick up at a mission instead.
