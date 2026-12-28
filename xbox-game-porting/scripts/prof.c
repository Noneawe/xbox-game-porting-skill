/* prof.c: a sampling profiler for machines where perf is not allowed (perf_event_paranoid). x86-64 Linux.
 *   gcc -shared -fPIC -O2 -o prof.so prof.c
 *   PROF_EXE=/mygame PROF_OUT=$PWD/prof.bin PROF_MAPS=$PWD/maps.txt LD_PRELOAD=$PWD/prof.so ./build/bin/mygame
 *   python3 prof_report.py prof.bin maps.txt build/bin/mygame [last seconds]
 * One sample per ms of the process's CPU time: time, address, thread name. */
#define _GNU_SOURCE
#include <signal.h>
#include <time.h>
#include <ucontext.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <fcntl.h>
#include <stdlib.h>
#include <unistd.h>
#include <stdint.h>
#include <string.h>
struct rec { uint64_t ns, rip, sp0; char name[16]; };
#define N 400000
static struct rec *R; static volatile int n;
static void h(int s, siginfo_t *i, void *c){ (void)s;(void)i;
  int k=__atomic_fetch_add(&n,1,__ATOMIC_RELAXED)%N; ucontext_t *u=c; struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);
  R[k].ns=t.tv_sec*1000000000ull+t.tv_nsec; R[k].rip=u->uc_mcontext.gregs[REG_RIP]; R[k].sp0=*(uint64_t*)u->uc_mcontext.gregs[REG_RSP]; prctl(PR_GET_NAME,R[k].name); }
__attribute__((constructor)) static void a(void){
  prctl(PR_SET_PTRACER, PR_SET_PTRACER_ANY); const char*o=getenv("PROF_OUT"); char x[300]={0}; readlink("/proc/self/exe",x,299); if(!o||!getenv("PROF_MAPS")||(getenv("PROF_EXE")&&!strstr(x,getenv("PROF_EXE")))) return;
  int f=open(o,O_RDWR|O_CREAT|O_TRUNC,0644); ftruncate(f,(off_t)N*sizeof*R); R=mmap(0,N*sizeof*R,PROT_READ|PROT_WRITE,MAP_SHARED,f,0);
  struct sigaction sa={.sa_sigaction=h,.sa_flags=SA_SIGINFO|SA_RESTART|SA_ONSTACK}; sigaction(SIGPROF,&sa,0);
  struct sigevent ev={.sigev_notify=SIGEV_SIGNAL,.sigev_signo=SIGPROF}; timer_t t; timer_create(CLOCK_PROCESS_CPUTIME_ID,&ev,&t);
  struct itimerspec it={{0,1000000},{0,1000000}}; timer_settime(t,0,&it,0);
  int l=open("/proc/self/maps",O_RDONLY),g=open(getenv("PROF_MAPS"),O_WRONLY|O_CREAT|O_TRUNC,0644); char b[4096]; int k; while((k=read(l,b,4096))>0) write(g,b,k); }
