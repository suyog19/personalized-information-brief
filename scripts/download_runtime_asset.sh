#!/usr/bin/env bash
set -euo pipefail
# TEST bootstrap only. Same pinned official release; no credentials or mirrors.
asset="${1:?asset name required}"
target="${2:?target required}"
if [[ ! "$asset" =~ ^(daprd|placement|scheduler)_linux_amd64\.tar\.gz(\.sha256)?$ ]]; then
  echo "Unsupported TEST runtime asset" >&2
  exit 1
fi
release="https://github.com/dapr/dapr/releases/download/v1.18.4"
api="https://api.github.com/repos/dapr/dapr/releases"
curl_args=(--fail --location --retry 3 --connect-timeout 10 --max-time 60
  --proto '=https' --proto-redir '=https')
if curl "${curl_args[@]}" "$release/$asset" -o "$target"; then
  exit 0
fi
echo "Direct TEST asset acquisition failed; trying the same official release asset API" >&2
metadata="$(dirname "$target")/dapr-release-v1.18.4.json"
if [ ! -s "$metadata" ]; then
  curl "${curl_args[@]}" -H 'Accept: application/vnd.github+json' \
    -H 'X-GitHub-Api-Version: 2022-11-28' "$api/tags/v1.18.4" -o "$metadata.tmp"
  mv -- "$metadata.tmp" "$metadata"
fi
identity="$(python - "$metadata" "$asset" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as source:
    release = json.load(source)
if (release.get("tag_name") != "v1.18.4" or release.get("draft") is not False
        or release.get("prerelease") is not False):
    raise SystemExit("Unexpected TEST runtime release")
matches = [a for a in release["assets"] if a.get("name") == sys.argv[2]]
if len(matches) != 1:
    raise SystemExit("Missing or ambiguous TEST runtime asset")
asset = matches[0]
identity = asset.get("id")
if type(identity) is not int or identity <= 0:
    raise SystemExit("Invalid TEST runtime asset identity")
if asset.get("url") != f"https://api.github.com/repos/dapr/dapr/releases/assets/{identity}":
    raise SystemExit("Unexpected TEST runtime asset origin")
print(identity)
PY
)"
curl "${curl_args[@]}" -H 'Accept: application/octet-stream' \
  -H 'X-GitHub-Api-Version: 2022-11-28' "$api/assets/$identity" -o "$target"
