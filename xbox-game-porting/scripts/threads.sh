#!/usr/bin/env bash
# threads.sh <pid> [seconds]: CPU time of every thread, in % of one core, and the fastest core's clock (Linux; Android through adb shell).
# The thread near 100% sets the frame rate. If none is, look for waiting: locks, sleeps, vsync, the GPU, a power limit.
P=$1; S=${2:-10}; HZ=$(getconf CLK_TCK 2>/dev/null || echo 100)
[ -d "/proc/$P/task" ] || { echo "no such process: $P" >&2; exit 1; }
snap() { for t in /proc/$P/task/*; do [ -r $t/stat ] && echo "${t##*/} $(sed 's/.*) //' $t/stat | cut -d' ' -f12,13) $(tr ' ' _ < $t/comm)"; done; }
A=$(snap); sleep $S; B=$(snap)
{ echo "$A"; echo "$B"; } | awk -v s=$S -v hz=$HZ '{t=$2+$3; if($1 in a) printf "%6.1f%%  %s\n", (t-a[$1])*100/hz/s, $4; else a[$1]=t}' | sort -rn | awk '$1+0>=1'
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq 2>/dev/null | sort -n | tail -1 | awk '{printf "fastest core now: %d MHz\n", $1/1000}'
