# Speed

## Measure first

1. A fixed scene with real play in it: opponents, effects, turning camera. See "real play" in testing-and-release.md.
2. `scripts/threads.sh <pid>`: the thread near 100% of a core sets the frame rate. Work on nothing else.
3. The profile of that thread: `prof.c` with `prof_report.py`, or `perf` / `simpleperf` where allowed.
4. Averages over 10 s, several of them. Write down the clock too: a warm phone or a 10 W laptop runs at a third of its top speed.
5. Know the cap. 30 of 30 is finished.

| Limiting thread | Meaning | What helps |
|---|---|---|
| the game (`guest-main`) | translated code | registers in a struct, memory types, x87 pointer, PGO, replacing one hot function by hand |
| the renderer (`nv2a-ack`) | draws, state, Vulkan driver | fewer draws and state changes, PGO of the runtime, vertex thread, caches |
| GPU | pixels | render scale, film upscaler and post effects off |
| none near 100% | waiting | locks, sleeps, vsync, two threads taking turns, power limit |

## What helped, largest first

| Change | Effect measured |
|---|---|
| **Game beside the renderer** instead of in turn (`RECOMP_ASYNC_KICK`, **patched**; [pull request](https://github.com/xenophobentx/xboxrecomp/pull/16)) | Burnout 3 on a Helio G96: 16 to 42 fps; Snapdragon SM7635: 49 to 60 |
| **Texture cache** 256 to 1024 entries, in levels that overflow it | Tony Hawk 3, Suburbia on the PC: 50 to 59 |
| **Sleep in the game's own busy waits** | Call of Duty 3: the largest gain on a PC with a 9.5 W limit, because the power goes to the renderer |
| **PGO of the runtime**, from this game's own play | about 20% less work for the renderer thread; Midtown Madness 3 on Android: 23-25 to 29-30 fps against a foreign profile |
| **Guest memory through a packed union**, compiled *without* `-fno-strict-aliasing` | code 15% smaller, game thread from 100% to about 84% |
| **Registers in one thread-local struct** | each thread-local variable in a loaded library costs a call; 18% of Call of Duty 3's game thread on Android |
| **x87 stack as a pointer** instead of an index modulo 8 | lets the compiler keep values in registers; needs balanced pushes and pops |
| **Vertices on their own thread** (`RECOMP_VTX_THREAD`, **patched**) | takes the gathering of vertices off the renderer |
| **Reuse vertices** gathered earlier in the same frame | 40-45% of the bytes were repeats in Midtown Madness 3; about +1 fps |
| **Fullscreen** instead of a window | about 25% on Linux in one game, probably the compositor's copy |
| **NEON** for sound mixing | takes load from the small cores |

## What did not help

- `-march=native` for the whole game: nothing.
- PGO of the game's own hot files: little in Call of Duty 3, about 4 fps in Red Dead Revolver together with the runtime.
- Letting threads run on all cores of a phone: 27 instead of 40 fps. Keep the two main threads on the two big cores.
- Pinning the sound thread to a big core: slower.
- Asking the phone for higher clocks (`uclamp`, a busy loop): no change.
- Keeping render targets on the GPU, in a game that does not read them back.

## The guest memory type

With all registers in one struct, any store to guest memory could, as far as the compiler knows, change a register. It must then reload all of them. Give guest accesses a type of their own:

- **GCC**: one packed `union` of all sizes. Accesses through it alias each other, never the register struct.
- **clang**: a union member counts as "may be anything", so use one packed `struct` per size, and keep the accesses `volatile` so that their order stays.

Test for wrong results after this change; it removes a safety net.

## Asynchronous kick

The game writes commands and goes on; the renderer follows on another core. Needs:

- correct fences and GPU wait loops (bring-up.md), or the game overwrites data still being read;
- frame pacing by sleep (`RECOMP_PRESENT_PACING=sleep`), or the wait burns the core;
- a stable game before you turn it on.

## Power as the budget

On a 10 W chip one busy core ran at 3.1 GHz, two at 1.4 GHz each, and the GPU takes from the same purse. So:

- every spin loop costs frame rate somewhere else: `timer_spin_us=0`, sleeping vblank waits, listed GPU wait loops;
- work removed from *any* thread speeds up all;
- a gain measured with one thread may vanish with four. Measure the whole game.

## Profile-guided compilation

1. Build with instrumentation (`-fprofile-generate`, clang: `-fprofile-instr-generate`).
2. Start play, **reset the counters** once in the level (menus and loading distort), play 30-60 s, write the profile.
3. Rebuild with the profile. Add `-fprofile-partial-training` in GCC, or functions you did not visit are compiled for size.
4. One profile per game and compiler. GCC's belongs to the build folder's path; clang's `.profdata` can be shipped.

## Replace a hot function by hand

Only after the general measures. In Midtown Madness 3 two box tests took 10% of the game thread because x87 code translates poorly. Written in plain C with the same inputs and outputs they nearly vanish. Compare with the original by `native-diff`.
