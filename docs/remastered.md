# Bridge Commander: Remastered on the Pi 5

[Bridge Commander: Remastered](https://www.gamefront.com/games/bridge-commander/file/bridge-commander-remastered) by VonFrank is a mod with new ships, textures, sounds and scripts. Version 1.2 runs on the Pi 5 with every graphics setting on HIGH. It also works in [widescreen at 1920x1080](#optional-widescreen-at-1920x1080), where the [speed fixes](#optional-speed-fixes) brought a four-ship battle up to about 60 frames per second, the game's own limit.

It's set up as a second copy of the game, so your original game and saves aren't changed. This repository doesn't include any of the mod's files.

## Setup

[`install.py`](../README.md#quick-setup-remastered-only) does everything on this page with one command and doesn't need the original game. The steps below add the mod as a second copy, next to an original game that's already set up.

Do the [main setup](../README.md#setup) first, including the video and cursor settings. The second copy picks them up.

1. Download the mod (1.78 GB) from the page above and leave it zipped in `~/Downloads`.
2. Close the game, open a terminal in this repository's folder, and run:

```bash
python3 remastered/setup-remastered.py
```

3. Run the scripts for the extras you want, in this order. The setup script already applies the stutter and zoom key fixes, but not these:

```bash
python3 remastered/widescreen.py           # 1920x1080
python3 remastered/skip-wait.py            # these three make the game faster
python3 remastered/skip-wait-battle.py
python3 remastered/fast-buffers.py
```

4. Start **Bridge Commander Remastered** from **Menu > Games**.
5. Open **Configure** and set every graphics option to **HIGH**. The frame rates on this page were measured that way unless a table says otherwise. If you ran `widescreen.py`, don't change the resolution there.

If the script can't tell which zip is the mod, add the zip's path to the end of the command.

[`setup-remastered.py`](../remastered/setup-remastered.py):

- copies `~/.wine-stbc` to `~/.wine-stbc-remastered` and only changes the copy
- replaces the copy's `data`, `scripts` and `sfx` folders with the mod's
- keeps your screen settings, so it starts at 1280x1024, and starts with no saves
- lets the game use up to 4 GB of memory, which the mod's author recommends
- applies the stutter and zoom key fixes below
- adds a launcher and a menu entry

**What has been tested:** on 31 December 2026, both games were built again from this guide on the same Pi, reusing the installed Box64 and Wine. With every script above, a four-ship battle at 1920x1080 on HIGH ran mostly at 60 to 61 fps. It dropped as low as 17 fps for a few seconds near the end, when the graphics chip was fully busy. A brand-new system hasn't been tried.

The [widescreen](#optional-widescreen-at-1920x1080) and [speed](#optional-speed-fixes) scripts are optional, and each section below explains what they do. If you set up the mod again, run them again too.

To remove the mod, delete the copy, its launcher and its menu entry. This also deletes any saves made in the Remastered copy:

```bash
rm -rf ~/.wine-stbc-remastered ~/.local/share/stbc-remastered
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

The mouse wheel changes speed in both versions of the game, so it still cancels orders. To make it zoom instead, add `--wheel-zoom`. You then set speed with the number keys. This option works in the game too.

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

## Optional: speed fixes

These three scripts make the Remastered copy faster without lowering the graphics. Close the game and run them in this order:

```bash
python3 remastered/skip-wait.py
python3 remastered/skip-wait-battle.py
python3 remastered/fast-buffers.py
```

Typical frame rates at 1920x1080 with everything on HIGH, as each one was added:

| Scene | Before | `skip-wait.py` | `skip-wait-battle.py` | `fast-buffers.py`, part 1 only | `fast-buffers.py`, both parts |
| --- | --- | --- | --- | --- | --- |
| Battle, one Prometheus against one Kessok Heavy | 15 fps | 15 fps | 21 to 22 fps | 30 to 31 fps | not measured |
| Battle, four ships | not measured | not measured | 18 to 25 fps | 29 to 31 fps | 60 fps |
| Battle, eight ships | not measured | not measured | not measured | not measured | mostly 55 to 61 fps |
| Bridge and Quick Battle setup screens | 19 to 20 fps | 33 fps | 33 fps | 36 fps | 60 fps |
| Main menu | 20 fps | 20 fps | not noted | 21 fps | 32 fps |

The game limits itself to 60 fps. Each battle figure comes from a single battle, so treat them as approximate. With everything on, the four-ship battle never dropped below 56 fps in any one second, and everything looked fine.

The eight-ship battle dipped to about 34 to 43 fps for roughly 15 seconds at its busiest, with a few shorter dips, but it didn't feel choppy. During the dips, the game's two busiest threads each used nearly a full processor core, so eight ships is probably about where the Pi starts to reach its limit. Memory use stayed under 1 GB, and the Pi peaked at 67°C without slowing itself down.

Battles with more than eight ships haven't been tried, and none of this has been measured at 1280x1024.

Each script has `--undo`, which turns off that fix and leaves the others alone.

### Skipping needless picture copies

Before drawing, the game waits for the graphics chip by locking its picture, then doesn't use it. Under Wine, that copies the whole picture back to memory in every frame. The game does this in two places. [`skip-wait.py`](../remastered/skip-wait.py) skips the one that slows the bridge and setup screens, and [`skip-wait-battle.py`](../remastered/skip-wait-battle.py) skips the one used in space battles.

Each changes two bytes in the Remastered copy's `stbc.exe`, and only if the code there looks as expected. Both save a backup first.

### Faster drawing in Wine

[`fast-buffers.py`](../remastered/fast-buffers.py) changes two things, for the Remastered copy only:

1. **It keeps a graphics feature on.** Wine 11.4 turns off `GL_ARB_buffer_storage` for 32-bit games like this one. Without it, the game spent about half of its main working time in battle waiting for Wine's drawing to catch up.
2. **It hides a slow one.** Wine uses `GL_ARB_copy_image` to copy large pictures while drawing. The Pi's graphics driver (Mesa 26.2.8 here) does those copies on the processor, which took up about half of the drawing work in battle. With the feature hidden, Wine uses the graphics chip instead.

The script saves a changed copy of one Wine file in `~/.local/share/stbc-remastered` and adds a few lines to the Remastered launcher. Wine itself, the graphics driver and the original game aren't changed, and it doesn't need `sudo`.

- **If you used the first version of this script,** which had only part 1, run the new one. You don't need to undo the old one first.
- **It only works with the Wine 11.4 build from Pi-Apps tested here.** With any other version, it stops without changing anything.
- **If Wine is updated later,** the game still starts, but without part 1, so it may be slower.
- **To check that it's on,** start Remastered from the menu, get to the main menu, quit, and run `python3 remastered/fast-buffers.py --check`.

### Tried and not recommended

- **Box64's fastest profile (`BOX64_PROFILE=fastest`):** battles were no faster. Bridge textures glitched, a crew member was stretched, and sound was wrong or missing.
- **[DXVK-Sarek](https://github.com/pythonlover02/DXVK-Sarek) in place of Wine's graphics:** the game started, but a black box covered the top left of the screen, so no battle was measured.
- **Wine's Vulkan mode:** the main menu's buttons were missing, so no battle was measured.
- **Wine's HLSL mode (`ffp_hlsl`):** battles were no faster, and memory use climbed from about 1 GB to 3.6 GB.
- **Turning off the wait for the screen refresh (`vblank_mode=0`):** the opening screens went from 58 to about 153 fps, but the four-ship battle stayed at about 28 to 31 fps. This was tried before part 2 of `fast-buffers.py` was added.

## Limits reported by others

- The mod's author warns that Quick Battles with more than about 20 ships can crash.
- The author also says the Sovereign's quantum torpedoes can go silent after a story mission. Choosing the mission from **Mission Select** brings the sound back.
- Some players say saves made in the mod won't load. **Mission Select** lets you pick up at a mission instead.
