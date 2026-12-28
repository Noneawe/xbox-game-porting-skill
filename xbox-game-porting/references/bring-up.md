# From the disc to the first picture

## 1. The disc

- `scripts/xdvdfs.py game.iso` lists the files and marks those a truncated image cuts off. One of ours (Call of Duty 3) lacked the end of 8 files and still looked like a normal image; check first.
- Images made for modified consoles may have a patched `default.xbe` (region and media flags changed). A `default.xbe_orig` beside it is often the untouched one. Existing ports check the hash.
- `scripts/xbe.py default.xbe` prints the XDK version of every library. It decides which D3D layout, sound library and quirks to expect.

| Library name | Meaning |
|---|---|
| `D3D8` | ordinary D3D: functions have whole bodies and can be recognized |
| `D3D8LTCG` | link-time optimized: arguments in registers, functions inlined, few signatures match |
| `DSOUND` | the sound processor (APU) must be alive before the menu |
| `XACTENG`, `XACTENLT` | sound banks on top of DSOUND |
| `WMADEC`, `XMV`, `WMVDEC`, `BINK` sections | music and film decoders; they use MMX, and overlay output |
| `XONLINES`, `XNETS` | network; answers of "not connected" are enough |

## 2. The project

```
mygame-linux/
  game_files/        the extracted disc (never committed)
  config/            seeds, spin waits, sed patches for the generated C
  src/main.c         host: settings, D3D addresses, crash handler
  src/recomp_manual.c  hand-written replacements
  src/recomp/gen/    generated C (never committed)
  xboxrecomp/        toolkit copy, with its licence files
  regen.sh           default.xbe -> C, repeatable, applies config/
  run-test.sh        run N seconds on test saves, dump pictures, collect errors
```

Start from the `src/`, `config/`, `regen.sh`, `run-test.sh` and `CMakeLists.txt` of an existing port with the nearest XDK version. It already holds the settings and fixes the bare template lacks.

`regen.sh` runs: XBE parser, disassembler with seeds, function identification, ABI analysis, translator, then the `sed` files. Keep **every** change to generated code in `config/*.sed` or a script that fails when its pattern is not found once. An edit made by hand is gone at the next regeneration.

Build notes:

- 10,000-20,000 functions, a million lines of C: 20 minutes on a small laptop, a compiler process can take over 1 GB. With 8 GB of memory use `-j3` or `-j4` and a memory cap (`systemd-run --user --scope -p MemoryMax=3200M ninja ...`).
- Hide the toolkit's options and defines from the generated files (link the libraries with `$<LINK_ONLY:...>` and give include paths by hand). Otherwise one changed option rebuilds everything.
- After regenerating, restore the time stamp of files that came out identical, so that only real changes compile.
- `-ffp-contract=off`: a fused multiply-add gives other results than x86. `-fwrapv`: the game relies on wrapping.

## 3. Addresses the runtime needs

`scripts/find_d3d.py default.xbe` finds the first two in every game tried here (six games, five D3D builds).

- **Device pointer**: the global that D3D functions load first.
- **GPU wait loops** (`spin_waits.json`): KickOff polls bit 16 of register `0x100410`; wait-for-idle compares the push buffer's GET with PUT. They become a sleep in the runtime.
- **Fence mirror, fence event, swap interval**: offsets inside the device.

| D3D | Fence mirror offsets | Fence event | Swap interval |
|---|---|---|---|
| D3D8 4039 | 0x30, 0x34 | 0x25C0 | 0x25E4 |
| D3D8 4721 | 0x30, 0x34 | 0x2564 | |
| D3D8LTCG 5233 | 0x2C, 0x30 | 0x196C | |
| D3D8 and D3D8LTCG 5849 | 0x2C, 0x30 | 0x1DCC | |

For another version: read the function that waits for a fence. It compares two fields of the device (the last issued fence and the completed one), then waits on an event that is also in the device. The setters are `xbox_Nv2aMirrorFence(device, a, b)`, and `xbox_Nv2aFenceEvent` and `xbox_Nv2aSwapInterval` **(patched)**.

Library code known from one game can be found in another with `scripts/sig.py`, if the XDK versions are close.

## 4. Settings to start from

Set as defaults in `src/main.c`, so that a variable set by hand wins.

| Setting | Why |
|---|---|
| `RECOMP_PB_BACKEND=vulkan`, `RECOMP_PB_EXEC=1` | carry out the GPU command stream |
| `RECOMP_VBLANK=1`, `RECOMP_FLIP_PACING=vblank`, `RECOMP_VBLANK_SYNC=display` | the game's clock |
| `RECOMP_AC97_READY=1`, `RECOMP_APU_DSP_ACK=auto` | sound start-up does not wait for ever |
| `RECOMP_USB=1`, `RECOMP_USB_PADS=2` | pads |
| `RECOMP_ASYNC_IO=1` | reads answer "pending"; without it some music streamers stop after one block |
| `RECOMP_DEBUG=cpuid_mmx=1` | film decoders look for MMX; films were black without it |
| `RECOMP_DEBUG=usb_port=2,usb_ndp=4` | hub port 3 is the console's first controller port; if the pad acts as player 3 |
| `RECOMP_PRESENT_PACING=sleep`, `RECOMP_DEBUG=timer_spin_us=0` | save power (see performance.md) |
| `RECOMP_ASYNC_KICK=1`, `RECOMP_VTX_THREAD=1` **(patched)** | game, renderer and vertices on separate cores. Turn on **after** the game is stable |

`RECOMP_DEBUG` is one variable with a comma-separated list.

## 5. Missing functions: do this before the first long test

1. Run the disassembler once, then `find_seeds.py default.xbe functions.json > config/seed_functions.json`, regenerate, and repeat until it finds nothing new. The games here needed 16 to 186 seeds, one of them 120 more found later.
2. A miss found later by `[ICALL] Failed to resolve VA 0x...` goes into `config/extra_functions.json` (`[{"start": "0x004EB770"}]`). `extra_functions.py` translates only that function and what it calls, in minutes instead of a full rebuild.
3. **Do not add just the one address.** Such functions come in rows. After one crash we fixed one address, and the next one crashed a little further. Find out *why* it was missed, correct the rule, and scan the whole image again.

Why functions are missed:

- the address stands only in a `mov`/`push` immediate or in a data table;
- it follows a function that ends in an endless loop, so there is no `ret` and no padding before it;
- a jump table was cut at a limit. One level script was a `switch` with 575 cases, and the limit was 256;
- a byte `CC` inside an instruction (`push <address of an exception handler>`) was taken for padding and cut a function in two;
- CRT maths (`exp`, `sinh`, `cosh`, `tanh`) jumps through a table into code that uses the caller's stack frame. Replace those entries with the C library's functions in `recomp_lookup_manual`.

## 6. Order of trouble on the way to the menu

1. Entry point, CRT start-up, thread creation.
2. File paths: case, `D:`, `T:`, `U:`, `Z:` drives, the cache partition. Log every open.
3. Sound start-up (waits for the sound processor to answer).
4. Direct3D creation, the first fence, the first flip.
5. Films, often the first thing shown.
6. Menu, pad, saves.

A hang with a black window is nearly always 3 or 4. Print all thread stacks before guessing.
