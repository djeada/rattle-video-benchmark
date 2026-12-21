#!/bin/bash
echo "date: $(date -Is)"; echo "uptime: $(uptime)"; echo "cpu: $(lscpu | grep 'Model name' | sed 's/.*: *//')"
echo "governor: $(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null)"
echo "rustc: $(rustc --version)"; echo "kernel: $(uname -r)"
echo "rattle sha256: $(sha256sum /home/USER/rattle_video/community/rattle-x86_64-linux/bin/rattle | cut -d' ' -f1)"
echo "top cpu users:"; ps -eo comm,%cpu --sort=-%cpu | head -5
