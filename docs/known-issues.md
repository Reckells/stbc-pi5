# Known issues

This page covers the original game. For the Remastered mod, see the [Remastered guide](remastered.md).

These come from the logs of 10 play sessions between 4 and 24 December 2026, plus screenshots and later tests. Only one of the 10 sessions crashed.

## Open

### One crash (5 December)

The game crashed once in the 10 logged sessions. The game's own report dates it to 5 December at 14:28. The Wine log shows this:

```
wine: Unhandled page fault on read access to 0000003C at address 00717106
```

That address is inside the game's own crash reporter, so this is a second crash that hid the first one. The game's report, `stbc.RPT`, stops just before the first crash's address. The reporter fails at that point when the address isn't in loaded memory, so the game had probably jumped to an invalid address.

The cause isn't proven. The main suspect is a [bug in the original game](https://github.com/Belorisa/stbc-decomp/blob/main/docs/original-bugs.md) where AI scripts keep using a ship after it has been destroyed. Three Quick Battles on 29 December, meant to trigger it, didn't crash even though the player's ship was destroyed each time. That makes this cause less certain, but doesn't rule it out.

If the game crashes, look for `stbc.RPT` next to `stbc.exe`. To record more detail for the next crash, start the game with:

```bash
WINEDEBUG=+seh ~/bin/stbc-launch.sh
```

### Crash when loading a save after losing a battle (29 December)

After losing a battle in Episode 7 and reloading the last save, the game crashed. Two earlier loads in the same session had worked. The game's report gives the address `00700B05`.

In the [reconstructed code](https://github.com/Belorisa/stbc-decomp/blob/main/src/game/TGSequence.cpp), that address is where a sequence of scripted actions, such as a cutscene or crew dialogue, is told that one of its actions has finished. The sequence's data was already invalid. The log suggests this happened while the game was clearing away the old mission, before it read the save. Why the data was invalid isn't known, and neither is whether the 5 December crash has the same cause.

It doesn't happen after every loss. In a later test in Episode 8, self-destructing and reloading the save a few times in the same session didn't crash.

**Suggested workaround, not proven:** after losing a battle, quit the game, start it again and then load the save.

### Wide translucent wedges in battle

Wide flat wedges sometimes stretch across the screen, as in the [battle screenshot](../images/battle.png). They were seen infrequently. In all seven screenshots, taken on 5 December in Episodes 7 and 8, they spread from a target that is badly damaged or already destroyed (Sensor Post 3 and Hybrid 3), never from the player's ship.

The cause isn't known. The main suspect is the game's Visible Damage feature, which [rebuilds a ship's hull shape](https://github.com/Belorisa/stbc-decomp/blob/main/src/game/VisibleDamageBuilder.cpp) as it takes damage. A few misplaced points in that shape could look like this. The fault could be in the game itself, Box64 or the graphics driver, and nothing links it to the crashes above. It hasn't been compared with the game running on a Windows PC.

Tests on 29 December didn't bring the wedges back:

- Quick Battles, including destroying a Comms Array three times
- a battle at the supply station in Episode 7, which was lost
- the hybrid ships in Episode 8

Sensor Post 3 wasn't tested again. The `EmulateModeset` setting was off on 5 December and on for these tests, so it may have made a difference, but that isn't proven.

**Suggested workaround, not tested:** from the main menu, open **Configure** and turn **Visible Damage** off in the graphics settings. Ships then no longer show hull damage. The setting can't be changed during a mission.

If the wedges come back and can be repeated, these two runs help narrow down the cause. The first bypasses the Pi's graphics driver and may be slow. The second makes Box64 more careful:

```bash
LIBGL_ALWAYS_SOFTWARE=1 ~/bin/stbc-launch.sh
BOX64_PROFILE=safest BOX64_DYNAREC_X87DOUBLE=1 ~/bin/stbc-launch.sh
```

### Wrong cursor picture during Alt+Tab

This one is minor and only affects how the cursor looks. When dragging with a mouse button held down and using Alt+Tab, the cursor keeps the picture from the window you're leaving. It changes to the right one when you release Alt+Tab. It doesn't seem to affect performance.

It was noticed on 30 December with the `GrabPointer` setting turned off. Whether that setting causes it, or it happened before too, isn't known.

## Fixed or worked around

| Problem | Fix | Status |
| --- | --- | --- |
| Startup logos and cutscenes play small in the top-left corner | Wine's `EmulateModeset` setting ([setup step 4](../README.md#4-make-the-videos-fill-the-screen)) | Confirmed on the Pi for the startup logo and cutscenes |
| Game fills only part of the screen | The launcher switches the display to 1280x1024 | Confirmed on the Pi |
| Sound cuts out | The launcher sets `PULSE_LATENCY_MSEC=60` | Confirmed on the Pi |
| Black screen after Alt+Tab, seen once on 2 December | Probably the same `EmulateModeset` setting, though the launcher was also added after the black screen was seen | No longer happens. On 24 December the picture came back after switching away once each from the startup videos, the main menu and the game itself |
| Cursor rubber-bands, or jumps backwards, as the mouse moves | Wine's `GrabPointer` setting, turned off ([setup step 5](../README.md#5-stop-the-cursor-rubber-banding)) | Reported fixed on the Pi on 30 December |

The fixes are credited in [sources](sources.md).

### Why the cursor rubber-banded

A log from the Pi with Wine 11.4, recorded before the fix, shows Wine sending the game false backward steps once it had captured the mouse at the first click:

| Left and right movement | Frames where the cursor went the wrong way |
| --- | --- |
| Before the first click | 1 of 213 |
| After the first click | 453 of 1,797 (about 25%) |

No second log was recorded with the fix on.

## Exit codes other than 0

An exit code other than 0 doesn't mean the game crashed. When it quits normally, the game returns a leftover number from its last window message. One session on 23 December ended with code 96, and its log shows a normal shutdown. For a real crash, look for `page fault` in the log.

## Log messages you can ignore

These also appear in sessions that ended normally:

- `fixme:opengl:make_context_current Disabling GL_ARB_buffer_storage extension on wow64`
- `fixme:d3d:wined3d_guess_card_vendor Received unrecognized GL_VENDOR "Broadcom"`
- `fixme:ddraw:...` lines
- `'import site' failed` and `'import exceptions' failed`
- `Exception TypeError: 'call of non-function (type None)' in <method ...> ignored`
