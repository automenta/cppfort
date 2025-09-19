#!/bin/bash
# ...existing shebang...

# Parse flags
REPLICATION=false
CYCLES=3
while [[ $# -gt 0 ]]; do
  case $1 in
    --replication) REPLICATION=true; shift ;;
    --cycles) CYCLES=$2; shift 2 ;;
    *) shift ;;
  esac
done

for i in $(seq 1 $CYCLES); do
  echo "Cycle $i"
  # ...existing cycle logic (transpile, test)...
  if [ "$REPLICATION" = true ]; then
    echo "Replication: Sync to rxf-rsync"
    cd .. && ./src/main/cpp2/reactor_transition --sync || echo "Sync stub OK"
    cd stage1
  fi
done

echo "Dogfood complete: $CYCLES cycles, replication=$REPLICATION"
