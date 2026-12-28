---
name: xbox-game-porting
description: Port original Xbox (2001) games to Linux and Android as native programs by static recompilation (XBE to C, with xboxrecomp and a Vulkan renderer). Use when the user wants to port, recompile or run an original Xbox game natively, has a default.xbe or an Xbox disc image, works with xboxrecomp, Takedawn, NV2A, XDK or D3D8 code, sees "[ICALL] Failed", "[UNIMPL]" or "[FAULT]" in such a port, or needs to fix its graphics, sound, input, crashes or frame rate, or to make its Android APK. Not for Xbox 360 games or for setting up an emulator.
---

# Porting original Xbox games

Distilled from seven games: Burnout 3 (an existing port, brought to Vulkan 1.1 phones) and Burnout Revenge, Call of Duty 3, Tony Hawk's Pro Skater 3, Midtown Madness 3, Red Dead Revolver and Need for Speed: Hot Pursuit 2, ported to Linux and Android from their discs.

**How it works.** The console is a 733 MHz Pentium III, an NV2A (GeForce 3 class) and 64 MB of shared memory. A tool translates the game's x86 code to C once. The C is compiled for x86-64 or arm64 and linked with a runtime that plays the console: kernel calls, GPU command stream, sound processor, USB pads. Nothing is interpreted while the game runs.

## Ground rules

- The user must own the game. Never publish or commit the disc image, `game_files/`, `default.xbe`, or the C generated from it. The repository holds the runtime, the config and hand-written code; each user regenerates the rest.
- Tests play on a copy of the saves, never on the player's own.
- One working tree for PC and phone. Get Linux right first: every tool is better there.
- Look at pictures. "No crash" and "60 fps" are both true of a black screen, and of a car standing still.
- Change one thing, then measure or look again. Write down what did **not** help.

## Workflow

| Step | Done when | Read |
|---|---|---|
| 1. Check the disc and identify the game | image complete, XDK version and sections known | [bring-up.md](references/bring-up.md) |
| 2. Make the project, generate the C, build | links, log shows the entry point | [bring-up.md](references/bring-up.md) |
| 3. Boot to the first picture | the menu shows and flips keep coming | [bring-up.md](references/bring-up.md), [symptoms.md](references/symptoms.md) |
| 4. Make it playable | pad, sound, films, saves, one level played | [symptoms.md](references/symptoms.md), [finding-bugs.md](references/finding-bugs.md) |
| 5. Make it look right | compared with the console's picture, 16:9 decided | [graphics.md](references/graphics.md) |
| 6. Make it fast | the game's own cap, or the limiting thread is known | [performance.md](references/performance.md) |
| 7. Android | installed, measured in real play | [android.md](references/android.md) |
| 8. Test widely and publish | every level and mode started; repository clean | [testing-and-release.md](references/testing-and-release.md) |

What each game needed, with numbers: [case-studies.md](references/case-studies.md). Look there for a game with the same XDK version or engine before starting.

## First thing to do with any problem

1. **Read the log from the top**, not from the crash. In this order: `[ICALL] Failed` (a function the analysis missed), `[UNIMPL]` (an instruction that does nothing), `[FAULT]`, then warnings about stubs. The first two are causes; faults and hangs are usually their effect, much later.
2. **Look the symptom up** in [symptoms.md](references/symptoms.md).
3. **Decide whose bug it is** before reading code:
   - wrong numbers, physics or logic: the translation. Compare with the original machine code (`scripts/native-diff/`);
   - wrong picture, right logic: the renderer. Find the draw call and its state;
   - hang: something waits. Print every thread's stack and ask *who should have woken it*;
   - crash that comes and goes: a race. The console had **one** CPU core and strict thread priorities, and the game relies on it;
   - the same on the real console: the game's own bug. Leave it, or fix it knowingly.
4. **Fix it once, in the shared place** (translator or runtime) if any other game could hit it. Use a per-game patch only for what is particular to the game.

## Ten lessons that cost the most time

1. **An instruction translated almost right is worse than a missing one.** `cvtss2si` rounds to nearest; a C cast truncates. That put a car into the wrong cell of the road grid and reset it every 1.3 s. Nothing in the log hinted at it.
2. **Any `[UNIMPL]` deserves a look.** A dropped `ldmxcsr` (rounding mode) made walls vanish for single frames near right angles.
3. **The analysis never finds every function.** Pointers in tables, callbacks passed in a `mov` or `push`, code behind an endless loop. Scan for them before playing (`scripts/find_seeds.py`), or the game dies an hour in.
4. **Threads that were safe on one core are not on eight.** DirectSound's worker walks lists without a lock; file and film threads use data before it is ready.
5. **Old and new D3D differ in offsets.** Fence, event and swap interval sit elsewhere in the device per XDK. Wrong ones hang after the first frame. Table in bring-up.md.
6. **Run the game beside the renderer, not in turn with it.** The biggest single gain: 16 to 42 fps on a phone.
7. **On a small machine power is the budget.** A busy wait on one core takes clock from all others. Sleep instead of spinning, everywhere.
8. **Profile-guided compilation needs the game's own profile, per platform.** Another game's profile gave 23-25 fps where its own gave 29-30.
9. **Widescreen belongs in the game's camera.** Stretching the projection later leaves objects culled at the edges.
10. **Measure what a player does.** A test that only holds the gas leaves the pack, drives alone and measures too high. Let the game's own AI drive.

## Tools in `scripts/`

Python 3.8+ (`capstone` where noted). `<xbe>` is `game_files/default.xbe`, `<functions.json>` comes from the toolkit's disassembler.

| Script | Use |
|---|---|
| `xdvdfs.py <iso> [folder]` | list or extract a disc image; finds truncated files |
| `xbe.py <xbe>` | title, XDK versions, sections, kernel imports |
| `find_d3d.py <xbe>` | the GPU wait loops and D3D's device pointer, in any XDK version |
| `find_seeds.py <xbe> <functions.json>` | functions reached only through pointers (capstone) |
| `extra_functions.py` | translate a few missed functions without a full regeneration (capstone; run from the toolkit's folder) |
| `disasm.py <xbe> <va> [n]` | read the original code (capstone) |
| `xref.py <xbe> <functions.json> <what>...` | who uses an address, a string or a float constant |
| `sig.py <known.xbe> <new.xbe> <va>...` | find a known game's library function in a new game (capstone) |
| `fpbal.py <generated folder>` | functions whose x87 pushes and pops do not balance |
| `native-diff/` | run the original machine code on a memory snapshot and compare it with the port |
| `prof.c`, `prof_report.py` | sampling profiler that needs no `perf` rights |
| `threads.sh <pid> [s]` | CPU time per thread: which one limits the frame rate |

## Which toolkit

- [sp00nznet/xboxrecomp](https://github.com/sp00nznet/xboxrecomp): the original recompiler and runtime. Good documentation in `docs/`; read `GETTING_STARTED.md` and `technical/lessons-learned.md`.
- [xenophobentx/xboxrecomp](https://github.com/xenophobentx/xboxrecomp), branch `takedawn`: adds the Vulkan renderer that reads the GPU command stream, the settings menu, touch controls and Android. **The base used here.**
- The copies inside the ports, for example [rdr-recomp](https://github.com/Noneawe/rdr-recomp)`/xboxrecomp`: the fork plus the fixes described here. On 2026-12-28 the switches and functions marked **(patched)** in these files existed only in such copies, so search the tree you have before relying on one.

Check facts against the tree in front of you: toolkits change, and addresses in the case studies belong to one edition of one disc.
