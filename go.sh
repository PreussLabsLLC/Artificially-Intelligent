#!/usr/bin/env bash
set -euo pipefail

episode=${1-S01E05}
if [[ ! $episode =~ ^[Ss][0-9]{2}[Ee][0-9]{2}$ ]] ||
   { (( $# > 1 )) && [[ $# != 3 || $2 != --output || -z ${3:-} ]]; }; then
    echo "Usage: $0 [S01E05 [--output FILE]]" >&2
    exit 2
fi

if (( $# )); then shift; fi
if (( $# )) && [[ $2 != /* ]]; then set -- --output "$PWD/$2"; fi
cd -- "$(dirname -- "$0")"
export UV_PYTHON="${UV_PYTHON:-$(command -v python)}"
episode=$(printf '%s' "$episode" | tr 'se' 'SE')
if [[ $episode != S01E01 && $episode != S01E02 && ! -f episodes/$episode-scenes.json ]]; then
    python agents/generate_scene_plan.py "$episode"
fi
exec python engine/produce_episode.py "$episode" "$@"
