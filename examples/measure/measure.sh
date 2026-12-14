#!/bin/bash
# run one command on the instance, print seconds, exit code, peak resident memory of the blender processes, peak used system memory.
#   bash in/measure.sh <label> '<command>'
# exit code 137 means the kernel killed the process for memory. the result line is printed in that case too, with the oom lines from dmesg.
label="${1:?label}" cmd="${2:?command}"
start=$(date +%s)
peak_rss=0 peak_used=0
bash -c "$cmd" &
pid=$!
while kill -0 "$pid" 2>/dev/null; do
	rss=$(ps -eo rss=,comm= | awk '$2 ~ /blender/ {s += $1} END {print s + 0}')
	used=$(free -m | awk '/^Mem:/ {print $3}')
	[ "$rss" -gt "$peak_rss" ] && peak_rss=$rss
	[ "$used" -gt "$peak_used" ] && peak_used=$used
	sleep 0.5
done
wait "$pid"
code=$?
echo "measure label=$label seconds=$(($(date +%s) - start)) exit=$code peak_blender_rss_mb=$((peak_rss / 1024)) peak_used_mb=$peak_used total_mb=$(free -m | awk '/^Mem:/ {print $2}')"
[ "$code" -eq 0 ] || dmesg 2>/dev/null | grep -i 'out of memory\|oom-kill' | tail -3
exit "$code"
