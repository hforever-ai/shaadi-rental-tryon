#!/usr/bin/env bash
set -euo pipefail

SESSION="${1:-shaadivastra_gpu}"
GPU="${2:-T4}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKER_PY="$SCRIPT_DIR/colab_worker.py"
AGY_COLAB="${HOME}/.local/bin/agy-colab-cli"
COLAB_BIN="${HOME}/.local/bin/colab"

echo "==> Ensuring Colab GPU session '$SESSION' (tier: $GPU)..."
"$AGY_COLAB" ensure --session "$SESSION" --gpu "$GPU"

echo "==> Uploading worker script to /content/shaadivastra_colab_worker.py..."
"$COLAB_BIN" --auth=adc upload -s "$SESSION" "$WORKER_PY" /content/shaadivastra_colab_worker.py || true

SETUP_SCRIPT="$(mktemp)"
cat > "$SETUP_SCRIPT" <<'PYEOF'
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

if ! "$COLAB_BIN" --auth=adc upload -s "$SESSION" "$WORKER_PY" /content/shaadivastra_colab_worker.py >/dev/null 2>&1; then
  # Fallback: embed worker inline if upload wasn't yet ready
  python3 -c '
import base64, sys
b64 = base64.b64encode(open(sys.argv[1], "rb").read()).decode()
s = open(sys.argv[2], "r").read()
open(sys.argv[2], "w").write(f"import base64; open(\"/content/shaadivastra_colab_worker.py\", \"wb\").write(base64.b64decode({b64!r}))\n" + s)
' "$WORKER_PY" "$SETUP_SCRIPT"
fi

echo "==> Installing FASHN v1.5 and starting worker on '$SESSION'..."
"$COLAB_BIN" --auth=adc exec -s "$SESSION" -f "$SETUP_SCRIPT" --timeout 600
rm -f "$SETUP_SCRIPT"

echo "==> Starting 7-day headless CUDA keep-alive (120s interval, caffeinate active)..."
exec caffeinate -i "$AGY_COLAB" keepalive --session "$SESSION" --gpu "$GPU" --interval-sec 120 --days 7.0
