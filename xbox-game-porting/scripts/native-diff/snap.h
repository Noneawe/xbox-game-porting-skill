/* Include in src/recomp_manual.c of a debug build: -DSNAP_FN=000A1234 -DSNAP_DIR='"/abs/path/snap"'.
 * Redirect one call of sub_<SNAP_FN> to snap_call() (sed on the generated C). While the file SNAP_DIR/req exists, the
 * next call writes guest memory and registers before (preN) and after (postN); 128 MB each. run32 then runs the original
 * code on preN, and cmp.py shows where it and the port disagree. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define SNAP_CAT2(a, b) a##b
#define SNAP_CAT(a, b) SNAP_CAT2(a, b)
#define SNAP_SUB SNAP_CAT(sub_, SNAP_FN)
extern void SNAP_SUB(void);

static void snap_put(const char *kind, int n)
{
    const size_t low = (64u << 20) - 0x10000, high = 64u << 20;
    const uint32_t r[8] = { g_eax, g_ecx, g_edx, g_ebx, g_esp, g_ebp, g_esi, g_edi };
    char f[512];
    FILE *o;

    snprintf(f, sizeof f, "%s/%s%d", SNAP_DIR, kind, n);
    if (!(o = fopen(f, "wb"))) { perror(f); return; }
    fwrite((void *)(uintptr_t)(0x10000 + g_xbox_mem_offset), 1, low, o);
    fwrite((void *)(uintptr_t)(0x80000000u + g_xbox_mem_offset), 1, high, o);
    fwrite(r, 4, 8, o);
    fclose(o);
}

/* The other threads go on while the file is written: if unrelated words differ, stop them or take several snapshots. */
void snap_call(void)
{
    static int n;

    if (unlink(SNAP_DIR "/req")) { SNAP_SUB(); return; }
    snap_put("pre", n);
    SNAP_SUB();
    snap_put("post", n);
    fprintf(stderr, "[SNAP] %d\n", n++);
}
