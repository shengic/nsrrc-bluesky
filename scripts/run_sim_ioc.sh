#!/usr/bin/env bash
# Start the simulated IOC in the foreground (Ctrl-C to stop).
# softIoc exits when stdin closes, so keep stdin open when backgrounding:
#   (sleep 36000 | scripts/run_sim_ioc.sh &)
set -e
HERE="$(cd "$(dirname "$0")/.." && pwd)"
exec softIoc -d "$HERE/config/sim_ioc.db"
