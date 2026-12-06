#!/usr/bin/env bash
set -euo pipefail

SESSION="${1:-shaadivastra_gpu}"
GPU="${2:-T4}"
HEALTH_URL="${SHAADIVASTRA_HEALTH_URL:-https://shaadivastra.aarambhax.in/api/health}"
INTERVAL_SEC="${COLAB_KEEPALIVE_INTERVAL_SEC:-120}"
MAX_DAYS="${COLAB_KEEPALIVE_DAYS:-7.0}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKER_PY="$SCRIPT_DIR/colab_worker.py"
AGY_COLAB="${HOME}/.local/bin/agy-colab-cli"
COLAB_BIN="${HOME}/.local/bin/colab"

# Ensure we run the entire 7-day supervision loop under macOS caffeinate (if available)
if [[ -z "${_SHAADIVASTRA_CAFFEINATED:-}" ]] && command -v caffeinate >/dev/null 2>&1; then
  export _SHAADIVASTRA_CAFFEINATED=1
  exec caffeinate -i bash "$0" "$@"
fi

build_setup_script() {
  local setup_script="$1"
  cat > "$setup_script" <<'PYEOF'
import importlib.util, os, subprocess, time

print("GPU:", subprocess.check_output(
    ["nvidia-smi", "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader"]
).decode().strip(), flush=True)

if importlib.util.find_spec("fashn_vton") is None or importlib.util.find_spec("fastapi") is None:
    print("==> Installing FASHN VTON v1.5 + FastAPI...", flush=True)
    subprocess.check_call(
        "pip install -q git+https://github.com/fashn-AI/fashn-vton-1.5.git fastapi uvicorn pillow requests gradio_client huggingface_hub",
        shell=True,
    )
else:
    print("✓ FASHN VTON v1.5 + FastAPI already installed, skipping pip.", flush=True)

if not os.path.exists("/usr/local/bin/cloudflared"):
    subprocess.check_call(
        "wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O /usr/local/bin/cloudflared && chmod +x /usr/local/bin/cloudflared",
        shell=True,
    )

subprocess.run("pkill -f shaadivastra_colab_worker.py || true; pkill -f cloudflared || true", shell=True)
subprocess.Popen(
    ["nohup", "python3", "-u", "/content/shaadivastra_colab_worker.py"],
    stdout=open("/content/worker.log", "w"),
    stderr=subprocess.STDOUT,
    stdin=subprocess.DEVNULL,
    start_new_session=True,
)

for _ in range(90):
    if os.path.exists("/content/worker.log"):
        log = open("/content/worker.log", "r", errors="replace").read()
        if "Registered with https://shaadivastra.aarambhax.in" in log:
            print(log[-1500:], flush=True)
            break
    time.sleep(2)
else:
    if os.path.exists("/content/worker.log"):
        print(open("/content/worker.log", "r", errors="replace").read()[-1500:], flush=True)
PYEOF
}

boot_colab_fashn_worker() {
  echo "==> [$(date '+%Y-%m-%d %H:%M:%S')] Ensuring Colab GPU session '$SESSION' (tier: $GPU)..."
  "$AGY_COLAB" ensure --session "$SESSION" --gpu "$GPU"

  echo "==> Uploading worker script to /content/shaadivastra_colab_worker.py..."
  "$COLAB_BIN" --auth=adc upload -s "$SESSION" "$WORKER_PY" /content/shaadivastra_colab_worker.py || true

  local setup_script
  setup_script="$(mktemp)"
  build_setup_script "$setup_script"

  if ! "$COLAB_BIN" --auth=adc upload -s "$SESSION" "$WORKER_PY" /content/shaadivastra_colab_worker.py >/dev/null 2>&1; then
    python3 -c '
import base64, sys
b64 = base64.b64encode(open(sys.argv[1], "rb").read()).decode()
s = open(sys.argv[2], "r").read()
open(sys.argv[2], "w").write(f"import base64; open(\"/content/shaadivastra_colab_worker.py\", \"wb\").write(base64.b64decode({b64!r}))\n" + s)
' "$WORKER_PY" "$setup_script"
  fi

  echo "==> Installing FASHN v1.5 and starting worker on '$SESSION'..."
  "$COLAB_BIN" --auth=adc exec -s "$SESSION" -f "$setup_script" --timeout 600
  rm -f "$setup_script"
}

check_vps_gpu_online() {
  curl -fsS --max-time 10 "$HEALTH_URL" 2>/dev/null | grep -q '"colabGpuOnline":true'
}

has_colab_session() {
  "$COLAB_BIN" --auth=adc sessions 2>/dev/null | grep -q "$SESSION"
}

boot_colab_fashn_worker

MAX_SECONDS="$(python3 -c "import sys; print(int(max(60.0, float(sys.argv[1]) * 86400.0)))" "$MAX_DAYS")"
START_EPOCH="$(date +%s)"
OFFLINE_STREAK=0

echo "==> Entering self-healing 24x7 supervision loop (interval: ${INTERVAL_SEC}s, duration: ${MAX_DAYS}d, health: $HEALTH_URL)..."
while true; do
  NOW_EPOCH="$(date +%s)"
  ELAPSED=$(( NOW_EPOCH - START_EPOCH ))
  if (( ELAPSED >= MAX_SECONDS )); then
    echo "==> Reached configured ${MAX_DAYS}-day keepalive window. Exiting cleanly."
    exit 0
  fi

  # 1. Single-beat CUDA/Colab session probe (reprovisions VM if Google recycled it)
  KEEPALIVE_OUT="$("$AGY_COLAB" keepalive --session "$SESSION" --gpu "$GPU" --once 2>&1 || true)"

  REBOOT_NEEDED=0
  if echo "$KEEPALIVE_OUT" | grep -qiE "reprovisioned_|No active sessions"; then
    echo "==> [$(date '+%Y-%m-%d %H:%M:%S')] Colab VM recycle detected -> re-bootstrapping FASHN worker..."
    REBOOT_NEEDED=1
  elif ! has_colab_session; then
    echo "==> [$(date '+%Y-%m-%d %H:%M:%S')] Colab session '$SESSION' missing -> re-bootstrapping FASHN worker..."
    REBOOT_NEEDED=1
  elif check_vps_gpu_online; then
    OFFLINE_STREAK=0
  else
    OFFLINE_STREAK=$(( OFFLINE_STREAK + 1 ))
    echo "==> [$(date '+%Y-%m-%d %H:%M:%S')] VPS reports colabGpuOnline=false (streak=$OFFLINE_STREAK/2)."
    if (( OFFLINE_STREAK >= 2 )); then
      REBOOT_NEEDED=1
    fi
  fi

  if (( REBOOT_NEEDED == 1 )); then
    OFFLINE_STREAK=0
    if ! boot_colab_fashn_worker; then
      echo "==> [$(date '+%Y-%m-%d %H:%M:%S')] Re-bootstrap failed cleanly; will retry next cycle." >&2
    fi
  fi

  sleep "$INTERVAL_SEC"
done
