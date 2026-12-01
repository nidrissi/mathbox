#!/usr/bin/env bash
# Pinned Linux x64 distributions from the official Claude and Antigravity manifests.
set -euo pipefail

root=$PWD
validators=$(mktemp -d "${RUNNER_TEMP:-/tmp}/plugin-validators.XXXXXX")
trap 'rm -rf "$validators"' EXIT
cd "$validators"
curl --fail --silent --show-error --location --retry 3 -o claude.zst \
  https://downloads.claude.ai/claude-code-releases/2.1.333/linux-x64/claude.zst
echo '016e97d633063573c7b8aea756769227eb4e08ec4c1da8bf77ddcd68f37d8c66  claude.zst' | sha256sum --check
zstd -dq claude.zst -o claude
chmod +x claude

curl --fail --silent --show-error --location --retry 3 -o agy.tar.gz \
  https://storage.googleapis.com/antigravity-public/antigravity-cli/1.5.21-6662629461196800/linux-x64/cli_linux_x64.tar.gz
echo 'bc704c0539f15dcf6f9b0661a68a2a5c18d63ef5e87061b677200e0c2f44cb93ab8920fd3db609cd54b061559620734955112fdc64900ddaa7c48ad621dc06ae  agy.tar.gz' | sha512sum --check
tar -xzf agy.tar.gz antigravity

cd "$root"
export DISABLE_AUTOUPDATER=1 AGY_CLI_DISABLE_AUTO_UPDATE=true
"$validators/antigravity" plugin validate .
"$validators/claude" plugin validate .claude-plugin/plugin.json
"$validators/claude" plugin validate --strict .claude-plugin/marketplace.json
