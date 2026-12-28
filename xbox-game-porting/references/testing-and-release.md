# Testing and publishing

## Scripts that play

- **Buttons from a file**: `RECOMP_PAD_LIVE=<file>`, one line per press (`a`, `start:300`, `x:1500`, second pad `p2-a`). A script writes lines at given seconds.
- **Pictures** at chosen seconds, pasted into one contact sheet. One glance covers a minute of play. `RECOMP_FB_DUMP` dumps frames.
- **Own saves** for tests (`RECOMP_SAVE_DIR`), with a finished profile, so that menus are short.
- Start timing is fragile: when the machine is busy, button presses miss their menu. Check in the pictures that the test reached the level before you believe its numbers.
- Reach any level: swap the level table in a **copy** of the executable, unlock in a copy of the data, or use the game's developer options.

## Real play

Holding the gas is not play. The car leaves the pack or stands at a wall, the scene is emptier and the numbers are too good. Hot Pursuit 2 gave 42-59 fps that way, and 34-50 in the pack.

**Let the game's own AI drive.** Racing games have opponents, attract modes and "AI takes over at the finish":

- look for a flag on the car that says "AI controlled" and the function that sets it (Burnout Revenge);
- or find where the race makes the player's driver object and make an opponent's one there (Hot Pursuit 2). Camera and dials stay the player's;
- keep it behind a variable, **off** by default;
- check that the race still ends properly. With no human left the game may stop early and estimate the times.

## What to test

- First start without any save; then create, save, load.
- Every level or track for at least 30 s; every mode once.
- Split screen, 4:3 and 16:9, settings menu, pause, quitting.
- At least one mission or race to its end. Most ports here were only tested at the start of levels, and the crashes users found were deeper in.
- After any change to the translator: the older scenes again.

State in the README what was **not** checked. A list of tested things without that reads as a promise.

## Checks that lie

- A failed build followed by a test of the old binary. Chain the steps so that the test cannot run, and print the version from the log.
- 60 fps while standing still, in a menu, or in a black window.
- An average that includes loading.

## Before publishing

1. New folder with a clean copy, own `.gitignore`: `game_files`, `src/recomp/gen/`, `saves/`, `*.iso`, `*.xbe`, `build/`, `deps/`, `*.apk`, keys, `.env`.
2. Run `regen.sh` in that copy and compare its output with the code of the released build. This finds fixes that never made it into `config/`.
3. Search for private things: home paths, names, addresses, tokens. **Binaries contain them too** (`__FILE__`, profile paths). Search the APK's libraries; a path can be replaced by one of the same length before signing.
4. Look at every screenshot.
5. Keep `LICENSE`, `NOTICE` and `LICENSES/` of the toolkit. Parts taken from xemu are LGPL. Credit the projects the port stands on.
6. README: which edition of the disc, what works, measured speed per device, what was not checked, how to add the user's own files, no affiliation with the publisher.
7. Release notes with the SHA-256 of the file. Install the **released** file once and start it.

Ask the user before anything public, and whether the repository shall be private or public.
