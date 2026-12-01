#!/usr/bin/env bash
# One-command launcher for development: simulated IOC + UI.
cd "$(dirname "$0")"
source "$(conda info --base)/etc/profile.d/conda.sh" && conda activate bluesky
exec python -m nsrrc_bluesky --sim-ioc "$@"
