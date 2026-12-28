# Symptom to cause

Found in real ports. "Check" is the cheapest way to tell whether it is this one.

## Boot and hangs

| Symptom | Cause | Check | Fix |
|---|---|---|---|
| Hangs after the first flip | fence offsets of another XDK version | main thread waits in D3D; offsets table in bring-up.md | set the right offsets and event |
| Hangs while saving, clocks stand still | `NtSetTimerEx` was an empty stub, the game's 100 Hz timer never ran | list the kernel calls that are stubs | implement the timer |
| Hangs, and the log counts skipped calls | an indirect call to null is skipped inside an endless loop | `[ICALL] target ... is not code`, count growing | find who should have filled the pointer |
| Wild address called at every boot | an event object on the stack, reused by plain writes; the host's event stayed signalled | the crash follows a USB or file completion | notice re-initialized objects (`ke_event_reinit`, **patched**) |
| Loading screen black, seems hung | the game writes the picture with the CPU into the **displayed** buffer and never flips; then it waits for a button | press START; watch writes to the front buffer | show the front buffer when it changes without a flip |
| Dies when a level or chapter starts | jump table cut at the translator's limit | `[ICALL] Failed`, the address lies inside a big `switch` | raise the limit, regenerate |
| Dies in one place of one mission | function never found by the analysis | `[ICALL] Failed to resolve VA` | seeds, and scan for its neighbours |
| Memory of the game is overwritten at start | contiguous allocations overlap the program image | dump the ranges handed out | keep the image out of the allocator |

## Crashes that come and go

| Symptom | Cause | Fix |
|---|---|---|
| Crash in the sound thread, often when a level or menu changes | DirectSound's worker walks its voice lists without a lock; on one CPU the more urgent thread could not be interrupted | run the worker under the same gate as other kernel dispatch (`xbox_DispatchGateEnter`) |
| Endless read over random memory before a race | the game marks a file request finished and *then* changes it; another thread has already reused it | swap the order in the generated C, by script |
| Film thread waits on a garbage handle | the thread starts before its creator has filled in the block | zero the block, let the thread wait for the last field |
| Crash in the intro, registers full of nonsense | x87 stack leak: `emms` must empty the stack, `ffree` must release a value | model both; `scripts/fpbal.py` lists suspects (a healthy game lists some too, where a function was cut into pieces) |
| Crash inside cooperative script threads | the game swaps stacks in assembly | give every script thread its own host stack (`ucontext`, or own assembly; Android has no `ucontext`) |

## Wrong behaviour

| Symptom | Cause | Fix |
|---|---|---|
| Car put back on the road every second or so; look-ups by position fail | `cvtss2si` translated as a C cast | round to nearest (keep truncation for `cvttss2si`) |
| Walls or objects vanish for single frames at certain angles | `ldmxcsr` dropped, the game calculates with truncation | implement the SSE rounding mode |
| Sound crackles or plays wrong after resampling | `pushal`/`popal` were no-ops | implement |
| Music stops after the first seconds | the streamer expects a read to stay pending | `RECOMP_ASYNC_IO=1` |
| File completions arrive too early | `ReadFileEx` must complete only in an alertable wait | queue as APC |
| 10 ms hitch every frame | DirectSound finds no sign of life from the sound processor and restarts it each frame | give the expected answer (`RECOMP_APU_DSP_ACK=auto`) |
| Runs faster than the console | an old D3D keeps the swap interval in its device | `xbox_Nv2aSwapInterval` (**patched**) |
| 29.4 fps instead of 30, a miss every 50 frames | the game waits 34 ms, then for the vblank | wait 33 ms |
| No pad buttons | the USB buffers' physical addresses were not translated | translate as the CPU's mirror does |
| Pad works, but as player 3, or only in some menus | first controller port is hub port 3 | `usb_port=2,usb_ndp=4` |

## Picture

| Symptom | Cause | Section in graphics.md |
|---|---|---|
| World missing, menus fine | fixed-function vertices from arrays | Fixed function |
| Ghost image twice as big, light in a quarter of the screen | multisample trick for fast fills | Multisampling |
| Everything squeezed into the left half | 2x anti-aliased buffer is twice as wide | Multisampling |
| No sky, fog or car shadows | W-buffer, depth read as texture, dot-product texture modes | Depth and special textures |
| Films black | MMX not reported; vertices with rhw 0; or the video overlay | Films |
| One split-screen half covers the other | window clip rectangle ignored | Clipping |
| Menu geometry scattered | sizes of packed attributes in inline arrays | Vertex data |
| Ground lit flat, no texture, during flashes | the game's own shader data | Game bugs |
| Picture darker than expected in the middle tones | the game sets a gamma ramp for old televisions | Colour |
| Buildings missing at the screen's edges in 16:9 | widened projection, not camera | Widescreen |
| Noisy pixels at edges, only on Mali | precision and edge rules differ by GPU | android.md |
