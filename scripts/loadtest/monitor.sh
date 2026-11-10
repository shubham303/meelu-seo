#!/usr/bin/env bash
set -u
HOST="${HOST:-root@31.220.20.109}"
OUT="$1"
STOP_FILE="$2"
MIN_AVAILABLE_MB="${MIN_AVAILABLE_MB:-1500}"
INTERVAL="${INTERVAL:-10}"

while true; do
  sample=$(ssh -o ConnectTimeout=10 "$HOST" '
    avail=$(awk "/MemAvailable/ {print int(\$2/1024)}" /proc/meminfo)
    load=$(cut -d" " -f1 /proc/loadavg)
    claude=$(pgrep -fc "claude" || true)
    echo "host avail_mb=$avail load1=$load claude_procs=$claude"
    docker stats --no-stream --format "{{.Name}} {{.CPUPerc}} {{.MemUsage}}" | grep -E "gvt5nrkbtc2pgrlozm6hhhoq|co1lgvbnbdx66kjgyz6c1gdz|loadtest-mocks|aoo4ubkusfjnqphhfczyghxo"
  ' 2>/dev/null)
  stamp=$(date +%s)
  echo "$sample" | sed "s/^/$stamp /" >> "$OUT"
  avail=$(echo "$sample" | sed -n 's/.*avail_mb=\([0-9]*\).*/\1/p')
  if [ -n "$avail" ] && [ "$avail" -lt "$MIN_AVAILABLE_MB" ]; then
    echo "$stamp STOP host memory available ${avail}MB < ${MIN_AVAILABLE_MB}MB" >> "$OUT"
    touch "$STOP_FILE"
  fi
  [ -f "$STOP_FILE.done" ] && exit 0
  sleep "$INTERVAL"
done
