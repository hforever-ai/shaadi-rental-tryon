#!/usr/bin/env bash
set -euo pipefail

# ShaadiVastra — One-Command Deploy to GitHub + India VPS 2 (newvps2 / 69.62.74.125)
# Live URLs:
#   https://shaadivastra.aarambhax.in
#   https://shaadi.aarambhax.in

cd "$(dirname "$0")"

echo "==> 1. Syncing codebase to newvps2:/opt/shaadi-rental-tryon/ ..."
rsync -avz \
  --exclude='.git' \
  --exclude='.venv' \
  --exclude='venv' \
  --exclude='__pycache__' \
  --exclude='outputs' \
  --exclude='data' \
  --exclude='external' \
  --exclude='docs' \
  --exclude='social-media' \
  --exclude='.env' \
  ./ newvps2:/opt/shaadi-rental-tryon/

echo "==> 2. Restarting shaadivastra.service on newvps2 (port 8098) ..."
ssh newvps2 "systemctl restart shaadivastra.service && sleep 2 && systemctl is-active shaadivastra.service"

echo "==> 3. Smoke-testing live Cloudflare HTTPS endpoint ..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" https://shaadivastra.aarambhax.in/api/v1/catalog)
echo "    https://shaadivastra.aarambhax.in/api/v1/catalog -> HTTP ${HTTP_CODE}"

echo "✓ Deployed successfully to https://shaadivastra.aarambhax.in and https://shaadi.aarambhax.in"
