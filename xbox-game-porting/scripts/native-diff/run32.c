/* run32 <pre> <out> <hex va>: maps a snapshot of guest memory at its own addresses (and at 0x80000000) and calls the
 * ORIGINAL machine code at va, on x86 Linux. No C library, so nothing of the host stands where the game does:
 *   python3 gen_thunks.py default.xbe > thunks.h
 *   gcc -m32 -O1 -fno-pic -no-pie -fno-stack-protector -nostdlib -static -Wl,-Ttext-segment=0x60000000 -o run32 run32.c
 * The code runs natively with your user's rights: only for a game you own and trust.
 * Kernel calls (the toolkit's thunk addresses, 0xFE000000 + 4 * index) pop their arguments and return 0. Device
 * registers are plain memory. So pick functions that compute: physics, maths, look-ups. */
typedef unsigned u;
static int sc(int n,u a,u b,u c,u d,u e,u f){int r;u v[2]={a,f};__asm__ volatile("push %%ebx;push %%ebp;mov (%%esi),%%ebx;push 4(%%esi);mov 8(%%esi),%%esi;pop %%ebp;int $0x80;pop %%ebp;pop %%ebx":"=a"(r):"a"(n),"c"(b),"d"(c),"D"(e),"S"((u[3]){a,f,d}):"memory","cc");(void)v;return r;}
static void hex(const char*s,u v){char b[80];int i=0;while(*s)b[i++]=*s++;for(int k=28;k>=0;k-=4)b[i++]="0123456789ABCDEF"[(v>>k)&15];b[i++]='\n';sc(4,2,(u)b,i,0,0,0);}
static void die(const char*s,u v){hex(s,v);sc(1,1,0,0,0,0,0);}
#define LEN ((64u<<20)-0x10000)
u R[8],Q[8],keep[2],target; unsigned short cw=0x27f; u mx=0x1f80;
struct ldt{u n,b,l,f;} L={-1u,0,0xfffff,0x51};
struct sa{void*h;u f;void*r;u m[2];};
static u altstk[4096],tibm[4096];
#include "thunks.h"
static void onsig(int s,void*i,u*uc){
 u ip=uc[5+14]-0xFE000000u;if(ip<sizeof ord*2&&args[ip/4]>=0){u o=ord[ip/4],*q=(u*)uc[5+7];uc[5+14]=q[0];uc[5+7]+=4+args[ip/4];static u c;
  uc[5+11]=o==126?(c+=100):o==127?733333333:0;uc[5+9]=0;return;}
(void)i;hex("signal ",s);hex("eip ",uc[5+14]);hex("eax ",uc[5+11]);hex("ecx ",uc[5+10]);hex("edx ",uc[5+9]);hex("esp ",uc[5+7]);
 u*sp=(u*)uc[5+7];for(int k=0;k<40;k++)if(sp[k]>=0x11000&&sp[k]<0x1000000)hex("  st ",sp[k]);sc(1,2,0,0,0,0,0);}
void run(void);
__asm__("run: pusha; mov %esp,keep; fninit; fldcw cw; ldmxcsr mx; mov R+4,%ecx; mov R+8,%edx; mov R+12,%ebx; mov R+20,%ebp; mov R+24,%esi; mov R+28,%edi;"
 "mov R,%eax; mov R+16,%esp; movl $back,(%esp); jmp *target; back: mov %eax,Q; mov %ecx,Q+4; mov %edx,Q+8; mov %ebx,Q+12; mov %esp,Q+16; mov %ebp,Q+20; mov %esi,Q+24; mov %edi,Q+28; mov keep,%esp; cld; popa; ret");
void go(u*sp){char**a=(char**)(sp+1);u n=0;for(char*c=a[3];*c;c++)n=n*16+(*c<='9'?*c-'0':(*c|32)-'a'+10);target=n;
 int f=sc(5,(u)a[1],0,0,0,0,0),o=sc(5,(u)a[2],0102|01000,0644,0,0,0);if(f<0||o<0)die("open ",f);
 int r;u hi=64u<<20;sc(93,o,hi*2,0,0,0,0);
 r=sc(192,0x10000,LEN,7,0x11,o,0x10);if(r!=0x10000)die("map low ",r);
 r=sc(192,0x80000000,hi,7,0x11,o,0x4000);if((u)r!=0x80000000u)die("map high ",r);
 for(u k=0;k<LEN;){int g=sc(3,f,0x10000+k,LEN-k,0,0,0);if(g<=0)die("read ",g);k+=g;}
 for(u k=0;k<hi;){int g=sc(3,f,0x80000000+k,hi-k,0,0,0);if(g<=0)die("read ",g);k+=g;}
 if(sc(3,f,(u)R,32,0,0,0)!=32)die("regs ",0);
 sc(192,0xFE800000,0x700000,7,0x32,-1,0);sc(192,0xFD000000,0x1000000,7,0x32,-1,0);
 struct sa s={onsig,0x08000004,0,{0,0}};struct{void*p;int f;u z;}st={altstk,0,sizeof altstk};sc(186,(u)&st,0,0,0,0,0);
 sc(174,11,(u)&s,0,8,0,0);sc(174,4,(u)&s,0,8,0,0);sc(174,5,(u)&s,0,8,0,0);sc(174,7,(u)&s,0,8,0,0);sc(174,8,(u)&s,0,8,0,0);
 u tib=(u)tibm;tibm[0]=-1u;
 L.b=tib;r=sc(243,(u)&L,0,0,0,0,0);if(r)die("tls ",r);__asm__ volatile("mov %0,%%fs"::"r"((L.n<<3)|3));
 run();sc(19,o,0,2,0,0,0);sc(4,o,(u)Q,32,0,0,0);hex("done eax ",Q[0]);sc(1,0,0,0,0,0,0);}
__asm__(".globl _start\n_start: mov %esp,%eax; and $-16,%esp; push %eax; call go");
