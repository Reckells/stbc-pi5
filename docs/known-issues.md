# Known issues

These come from the logs of 10 play sessions between 4 and 24 December 2026, plus screenshots. Eight of the 10 sessions exited normally.

## Open

### One crash (4 December)

The game closed with code 5 after trying to read invalid memory:

```
wine: Unhandled page fault on read access to 0000003C at address 00717106
```

It happened once in the 10 logged sessions. The cause is unknown.

### One unexplained exit (23 December)

The game closed with code 96. The log shows no crash, and the cause is unknown.

### Wide translucent wedges in battle

In the [battle screenshot](../images/battle.png), wide flat wedges stretch from the target across the screen. They may be a drawing error, but that is a guess from one image. It hasn't been compared with the game running on a Windows PC.

## Fixed or worked around

| Problem | Fix | Status |
| --- | --- | --- |
| Startup logos and cutscenes play small in the top-left corner | Wine's `EmulateModeset` setting ([setup step 4](../README.md#4-make-the-videos-fill-the-screen)) | Confirmed on the Pi for the startup logo and cutscenes |
| Game fills only part of the screen | The launcher switches the display to 1280x1024 | Confirmed on the Pi |
| Sound cuts out | The launcher sets `PULSE_LATENCY_MSEC=60` | Confirmed on the Pi |
| Black screen after Alt+Tab, seen once on 2 December | Probably the same `EmulateModeset` setting, though the launcher was also added after the black screen was seen | No longer happens. On 24 December the picture came back after switching away once each from the startup videos, the main menu and the game itself |

The fixes are credited in [sources](sources.md).

## Log messages you can ignore

These also appear in sessions that ended normally:

- `fixme:opengl:make_context_current Disabling GL_ARB_buffer_storage extension on wow64`
- `fixme:d3d:wined3d_guess_card_vendor Received unrecognized GL_VENDOR "Broadcom"`
- `fixme:ddraw:...` lines
- `'import site' failed` and `'import exceptions' failed`
- `Exception TypeError: 'call of non-function (type None)' in <method ...> ignored`
