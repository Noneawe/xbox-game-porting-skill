# How to look for the cause

Ordered by what found the most for the least work.

## 1. Compare with the original machine code

The original is a perfect reference and it runs on any x86 PC. `scripts/native-diff/` runs one function of `default.xbe` natively on a snapshot of the port's memory and lists the words where the two disagree.

1. Choose a function near the wrong result: the physics step, the ground look-up, the matrix setup.
2. Include `snap.h` in a debug build, redirect one call to `snap_call()` with `sed`, play to the place, `touch snap/req`.
3. `python3 gen_thunks.py default.xbe > thunks.h`, compile `run32.c` (command in its header; needs 32-bit GCC support), then
   `./run32 snap/pre0 snap/nat0 <va>` and `python3 cmp.py snap/pre0 snap/post0 snap/nat0`.
4. If they disagree, go one level down: the same with the functions it calls. Three or four rounds end at a few instructions.
5. If they **agree**, the fault is in the input. Go to the caller.

This found the `cvtss2si` bug, which left no trace in any log. Use it as soon as numbers or physics look wrong.

Limits: kernel calls return 0 and devices are plain memory, so it suits functions that calculate. Other threads keep running while the snapshot is written; ignore words nobody in the function touches. The pushed return address below the old stack pointer always differs.

## 2. Watch who writes a value

When a value turns wrong (speed becomes 0), put a hardware watchpoint on it. In `gdb`: `watch *(int*)(g_xbox_mem_offset + 0x82D106F0) if ...`, then `bt`. The generated functions carry the guest address in their name (`sub_000A3DD0`), so the host's backtrace is the game's call stack. Link with `-rdynamic`.

Tell `gdb` to pass signals the runtime uses: `handle SIGSEGV SIGBUS SIGUSR1 SIGUSR2 SIG34 SIG35 nostop noprint pass`.

## 3. A hang: who should have woken it?

`gdb -p <pid> -batch -ex 'thread apply all bt 14'`. Name each thread's wait, then ask which event, timer, fence or interrupt ends it and who sends that. Typical answers: a stubbed kernel call, a wrong device offset, a completion delivered on the wrong thread.

If attaching is forbidden (`ptrace_scope`), start the game under `gdb`, or let the program allow it with `prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY)`. Do not change system settings without asking the user.

## 4. Strings lead to code

Games are full of names: file names, option names, error texts. `scripts/xref.py default.xbe functions.json AIRacers.ini` gives the function that uses the string. From there read callers and tables.

- Constants lead there too: `f:1.3333334` finds the aspect ratio, and so the camera.
- C++ class names in the image (RTTI) and `.ini` files name the systems of the game.
- **Developer options left in the game** are gold for testing: Red Dead Revolver parses `unlockall`, `invulnerable` and more from an argument list the console never fills. Hot Pursuit 2 has such a table too. Hand the parser your own `argc`/`argv`.

## 5. Known engine, known answer

Recognize the engine and read what is public about it. Call of Duty 3 still has Quake 3's `Com_Frame`; RenderWare and Bink behave the same in every game. The XDK's libraries repeat too: a D3D or DirectSound function solved in one game is solved in all with that version (`scripts/sig.py`).

[xemu](https://github.com/xemu-project/xemu)'s source is the best description of the NV2A and the sound processor. Mind its licence if you copy code (LGPL and GPL parts).

## 6. A wrong picture: find the draw

1. Dump frames (`RECOMP_FB_DUMP=<prefix>`), find the first wrong one.
2. Log the draws of that frame with their state: target, format, anti-aliasing field, depth mode, texture modes, blend, clip.
3. Leave draws out by halves until the wrong thing disappears.
4. Compare that draw's state with one that works. The difference is usually one register the renderer does not know.

## 7. Bisect the port itself

Switch features off before reading code: asynchronous kick, vertex thread, caches, PGO, `-O2`. If the bug goes away with threads off, it is a race. If it goes away at `-O0` or with `-fno-strict-aliasing`, suspect the generated code's types or undefined behaviour.

## 8. Rare crashes

- Repeat the scene in a loop with a script and count. "Two clean runs" is no proof for a crash that came once in five.
- A crash address inside a list walk or a virtual call means the object was freed: look for the second thread.
- Think in the console's terms: one core, priorities. *Which thread could never interrupt this code there?* That thread now can.

## Habits

- When something is found, scan the other games and the whole image for the same thing.
- Write a small test for a fixed instruction, with values that tell the wrong version from the right one (2.7 for rounding, not 2.0).
- After three failed guesses stop guessing; build a way to see.
