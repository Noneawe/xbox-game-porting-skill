# Graphics: what the NV2A does that a plain renderer misses

The renderer reads the push buffer (the GPU's command stream) and draws it with Vulkan. The game's D3D library runs as translated code; only what reaches the GPU matters. So "D3D call X is not supported" is never the question. The question is which NV2A register or method has no meaning yet.

## Fixed function

Older games (XDK 4039) draw the whole world with the fixed-function vertex unit: matrices, lights, texture generation. Menus use pre-transformed vertices, so they work while the world is missing. Solution: build an NV2A-style vertex program from the current fixed-function state and run it on the GPU (`nv2a_ff_program.c`, **patched**).

## Multisampling

The surface format has an anti-aliasing field, and games use it in odd ways.

- **2x**: the back buffer is twice as wide as the picture. Take the width into account when presenting and when it is read as a texture.
- **4x as a fill trick**: Red Dead Revolver switches its *ordinary* buffer to 4 samples for full-screen quads. The hardware then fills four pixels for each one. Coordinates cover 360x240, the effect 720x480. Scale clip, scissor and vertices by 2 in both directions for those draws (`aa4()`, **patched**).

If there is a ghost image, a half or a quarter of the screen, look at this field first.

## Depth and special textures

Midtown Madness 3 needed all of these for sky, clouds, fog and car shadows:

- **W-buffer**: depth is linear in w. If the depth buffer is later read as a texture, convert with the w range of the last depth *write*, not the current one.
- **Dot-product texture modes** (`DOTPRODUCT`, `DOT_ST`, `DOT_STR_3D`) and dependent reads (`AR`, `GB`): stages feed each other.
- **3D textures**, compressed ones too.
- **Render targets that share memory** at different sizes or formats: keep them on the GPU and copy there. Reading them back to memory cost nine stalls a frame.

## Clipping

Split screen uses D3D's scissor, which arrives as window clip rectangles (`SET_WINDOW_CLIP`). Without them player 1's half draws over player 2's.

## Vertex data

- Packed attribute types in `INLINE_ARRAY` have their own sizes. Wrong sizes scatter the menu.
- Index buffers may be used directly; expanding them costs time.
- `rhw` 0 occurs in film quads. Do not divide by it.

## Films

Black films have several causes; check in this order:

1. The decoder asks `cpuid` for MMX and gives up without it.
2. The film's quad has rhw 0.
3. The film goes to the **video overlay** (PVIDEO), not into the 3D picture. Compose it over or under the frame by the colour key.
4. The decoder's thread waits on a handle that is not there yet (see symptoms.md, crashes).

## The picture without a flip

A game may write to the buffer on screen with the CPU: loading bars, blinking lamps. A renderer that presents only on flips shows black or an old frame. Learn the front buffer's address from the display mode call, and present again when its memory changes.

## Widescreen

1. Does the game know 16:9 itself? Report a widescreen console (`RECOMP_DISPLAY_WIDESCREEN=1`) and look. Burnout Revenge has its own mode.
2. If not, change the **camera's lens**: find the function that takes field of view, aspect, near and far (search the constant 1.3333334, see finding-bugs.md). Widen the angle, `atan(tan(fov/2) * 4/3) * 2`, and the aspect by 4/3. The game then derives projection *and* culling from it.
3. Do not widen only the projection matrix: objects at the sides vanish, because culling still uses 4:3.
4. Leave out cameras for reflections, shadows and square textures. In split screen the aspect is another multiple of 4/3.
5. Text and dials get stretched. Say so in the README; correcting every HUD element is a project of its own.

## Colour

The gamma ramp darkens or lightens for televisions of the time. Check whether the picture is meant to be so before "fixing" it. We ignore the ramp of Red Dead Revolver on purpose.

## Game bugs

Some faults are on the disc. Four terrain shaders in Call of Duty 3 have an empty final combiner and add the light of explosions without texture. Correct the data at start-up, name it in the code as the game's bug, and keep it in the per-game source.

## Texture cache

A cache smaller than what one frame binds is worse than none: everything is uploaded again in every frame. Log uploads per frame. More than a few in a still scene means the cache is too small (256 entries were too few for three levels of Tony Hawk 3; 1024 solved it).
