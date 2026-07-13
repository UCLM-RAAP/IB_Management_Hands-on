#!/usr/bin/env bash
set -euo pipefail

NETFILE="${1:?Usage: start-fabric.sh <topology.net> (see topologies/)}"

exec ibsim -s "${NETFILE}"
