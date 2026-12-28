# Android

Same source tree, built with the NDK for arm64. Vulkan 1.1 is enough with stand-ins for the 1.3 calls (dynamic rendering, extended dynamic state). SDL2 gives the activity, input and sound; the game is `libmain.so`.

## Before the first build

- NDK, build tools, JDK, and SDL2 plus glslang built for arm64 (Takedawn's `fetch-deps.sh` makes them). Downloads and licences are the user's decision: ask.
- Do not take the PC's `-march` or GCC's profile along.
- Sign every build with the same key, or updates are refused. Number builds and show the number in the app's name: "which version do you have?" comes up every time.
- `ucontext` is missing in bionic, so coroutine switches need own assembly (save x19-x30, d8-d15). Rounding mode is in `FPCR`, not `MXCSR`.
- Memory order: x86 keeps stores in order, arm64 does not. Locks and flags that the game sets by plain writes may need barriers.

## Installing and files

- `adb install` can be refused (`INSTALL_FAILED_USER_RESTRICTED`, "Install via USB" switched off, common on Xiaomi). Push the APK to `Download` and let the user install it. Later `adb install -r` usually works.
- **Start the app once before pushing the game files.** A `files/` folder made by `adb` can be unreadable to the app (seen on Android 15).
- Game files go to `/sdcard/Android/data/<package>/files/game_files/`. Leave out what the game does not need: dashboard updates, films of other resolutions, caches.
- Write the log to a file in the same folder. Set variables from a text file there; that spares a rebuild per experiment.

## Speed on phones

- Two big cores: game on one, renderer on the other, everything else on the small ones. The vertex thread must not share the renderer's core.
- Make an own PGO profile on the phone. No signals there: poll for files `pgo-reset` and `pgo-write`.
- Thread-local variables are expensive in a loaded library. One struct for all.
- Phones slow down when warm (big cores at 0.8-1.3 GHz in our tests). Measure for minutes, and judge at that clock.
- Render scale is the lever for the GPU; the ports here use 1x to 1.5x of 640x480.

## GPU differences

- Mali: noisy pixels at picture edges where Adreno and Intel showed none. Test on both families.
- Compile shaders ahead where possible; the first appearance of an effect may stutter.

## Touch

- Separate layouts for menus and for play. Switch automatically with something only play does: the swap interval, or a function that runs only while driving. Check the pause menu: physics steps may run there too.
- Label buttons with what they do (GAS, BRAKE), not with the console's letters. A stick that appears under the thumb works better than a fixed one.
- Keep pause and settings away from the game's own texts.
- Many phones refuse `adb shell input`, so real touches can only be tested by the user. Say so. Feed the pad from a file (`RECOMP_PAD_LIVE`) for everything else.

## Privacy

Screenshots of a phone can catch notifications. Look at every picture before it leaves the machine; delete those with private content.
