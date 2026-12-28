# Case studies

Speed at render scale 1x unless noted. PC: Intel Pentium N6000, 9.5 W for CPU and GPU together. Phone A: Redmi Note 11 Pro (Helio G96, Mali-G57). Phone B: Xiaomi with Snapdragon SM7635 (Adreno 810).

| Game | XDK, D3D | Engine | Cap | PC | Phone A | Phone B |
|---|---|---|---|---|---|---|
| [Burnout 3](https://github.com/Noneawe/burnout3-recomp) | D3D8LTCG 5849 | RenderWare | 60 | playable, not measured | about 42 (Vulkan 1.1 build) | 60 |
| [Burnout Revenge](https://github.com/Noneawe/burnout-revenge-recomp) | D3D8LTCG 5849 | RenderWare | 60 | 25-35 (2x) | 51-59 (1.5x) | 56-60 (1.5x) |
| [Call of Duty 3](https://github.com/Noneawe/cod3-recomp) | D3D8 5849 | from Quake 3 | 30 | 29-30 | 29-30, dips to 21 | 28-30 |
| [Tony Hawk's Pro Skater 3](https://github.com/Noneawe/thps3-recomp) | D3D8 4039 | RenderWare | 60 | 50-60 | 44-60 | not measured |
| [Midtown Madness 3](https://github.com/Noneawe/mm3-recomp) | D3D8LTCG 5233 | DICE's own | 30 | 26-30 | 29-30 | not tried |
| [Red Dead Revolver](https://github.com/Noneawe/rdr-recomp) | D3D8 5849 | Angel | 60 | 44-57 | 40-58 | 59-60 |
| Need for Speed: Hot Pursuit 2 | D3D8 4721 | EAGL | 60 | 34-50 | 53-60 | not tried |

## Burnout 3

The port existed (Takedawn). Work here: Vulkan 1.1, and the discovery that game and renderer took turns. Letting them run side by side turned 16 fps into 42. Several earlier builds had been tuned without a measurement in a race, and none of them helped.

## Burnout Revenge

- Clock and saving hung: `NtSetTimerEx` was empty.
- DirectSound restarted the sound hardware every frame, 10 ms each.
- Rare crash before a race: the game's file thread changes a request after handing it back. Closed by a script that patches the generated C and fails if its pattern is gone.
- The game's AI can drive the player's car through one byte of the car.

## Call of Duty 3

- `Com_Frame` spins until 34 ms have passed. Sleeping there, and 33 ms, was the largest gain.
- Mission scripts are cooperative threads that swap stacks in assembly.
- Walls vanished for single frames: `ldmxcsr` was dropped, the game's sine was wrong near right angles.
- An event on the stack, reused by plain writes, called a wild address at each boot.
- Crashes deep in missions came from missing functions behind an endless loop. The first fix added one address; the next one crashed further on; the second fix corrected the rule.

## Tony Hawk's Pro Skater 3

The oldest XDK. World in fixed function, swap interval in the device, 2x buffer twice as wide, films with rhw 0, USB buffers by physical address, music that needs pending reads. Three slow levels were one small texture cache.

## Midtown Madness 3

The richest use of the GPU: W-buffer, depth as texture, dot-product modes, 3D textures, overlay films, a loading screen drawn into the front buffer. The game thread is the limit, so the gains came from how the generated C is typed and compiled. Its WMA decoder leaks three x87 values per call and relies on `emms`. A random crash on entering a city was DirectSound's unlocked worker.

## Red Dead Revolver

Ghost image and quarter-screen light: the 4-sample fill trick. A level script with 575 `switch` cases met a limit of 256. The pad sat in the third port. The game parses developer options from an argument list it never gets.

## Need for Speed: Hot Pursuit 2

The car was put back every 1.3 s. Found by running the original physics natively on a snapshot, function by function, down to one `cvtss2si`. Also `pushal`/`popal`, and a function cut in two by a `CC` byte inside an address. With an opponent's driver object in the player's place the game drives itself, but it then ends the race after about three minutes with estimated times.
