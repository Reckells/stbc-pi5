# Bridge Commander: Remastered on the Pi 5

[Bridge Commander: Remastered](https://www.gamefront.com/games/bridge-commander/file/bridge-commander-remastered) by VonFrank is a mod with new ships, textures, sounds and scripts. Version 1.2 runs on the Pi 5 with every graphics setting on HIGH. A one-on-one battle was smooth enough to play at 1280x1024. [Widescreen at 1920x1080](#optional-widescreen-at-1920x1080) also works, but battles are choppier.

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
- keeps your screen settings, so it starts at 1280x1024, and starts with no saves
- lets the game use up to 4 GB of memory, which the mod's author recommends
- applies the stutter and zoom key fixes below
- adds a launcher and a menu entry

**What has been tested:** an earlier version of this script set up the copy that runs on the Pi. The two fixes were then applied there by hand and confirmed. Since they were added to the script, it has only been tested with stand-in files.

The widescreen and faster menus scripts below are separate and optional. Both have run on the Pi.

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

## Optional: widescreen at 1920x1080

Close the game and run:

```bash
python3 remastered/widescreen.py
```

In testing, the mouse worked and nothing looked stretched. The original game stays at 1280x1024.

- **Don't change the resolution in Configure.** The game's own list doesn't normally include 1920x1080, so you'd lose widescreen. If that happens, run the script again.
- **Choppy videos:** the start videos looked a little choppy. The script uses the mod's smaller videos, which appear to have about half as many frames as the large ones.

To go back to 1280x1024, run it again with `--undo`.

**Why it needs a script:** at 1920x1080 the mod picks its large 1440x1080 videos, but the game always plays full-screen videos on a 640x480 screen. The video doesn't fit, and the game closes at startup with a crash in `binkw32.dll`. [`widescreen.py`](../remastered/widescreen.py) makes the mod's scripts use its 480-line videos instead, and changes the resolution in the game's settings and the launcher. If it prints a line starting with `NOTE`, it found a video choice it doesn't recognize, and the game may close when that video plays.

## Optional: faster bridge and setup screens

Before drawing each frame, the game waits for the graphics chip by locking the finished picture. Under Wine, that copies the whole picture back to memory every time. [`skip-wait.py`](../remastered/skip-wait.py) makes the game skip that step. Close the game and run:

```bash
python3 remastered/skip-wait.py
```

It changes two bytes in the Remastered copy's `stbc.exe`, and only if the code there looks as expected. It keeps a backup, and `--undo` restores it. Nothing looked wrong with it on.

Typical frame rates at 1920x1080 with everything on HIGH:

| Scene | Before | After |
| --- | --- | --- |
| Bridge and Quick Battle setup screens | 19 to 20 fps | 33 fps |
| Main menu | 20 fps | 20 fps |
| Battle, one Prometheus against one Kessok Heavy | 15 fps | 15 fps |

## Still open: battle speed

The same battle ran at about 19 fps at 1280x1024 and about 15 fps at 1920x1080, which was playable but noticeably choppy. These are single battles, so treat the difference as rough. The processor is the limit, as the graphics chip was only about 25% busy. What slows the battles down isn't known yet, and work on it is paused.

For more speed at 1280x1024, use the MED settings described under the stutter fix. They haven't been measured in widescreen.

Two things were tried and aren't recommended:

- **Box64's fastest profile (`BOX64_PROFILE=fastest`):** battles were no faster. Bridge textures glitched, a crew member was stretched, and sound was wrong or missing.
- **[DXVK-Sarek](https://github.com/pythonlover02/DXVK-Sarek) in place of Wine's graphics:** the game started, but a black box covered the top left of the screen, so no battle was measured.

## Limits reported by others

- The mod's author warns that Quick Battles with more than about 20 ships can crash.
- The author also says the Sovereign's quantum torpedoes can go silent after a story mission. Choosing the mission from **Mission Select** brings the sound back.
- Some players say saves made in the mod won't load. **Mission Select** lets you pick up at a mission instead.
