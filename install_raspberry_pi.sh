#!/usr/bin/env bash
set -euo pipefail

# Native Raspberry Pi OS (Bookworm/Trixie aarch64) setup script for BQ76952 Python Backend

echo "=== BQ76952 BMS Backend - Raspberry Pi 5 Installer ==="

ARCH="$(uname -m)"
if [[ "${ARCH}" != "aarch64" && "${ARCH}" != "armv7l" ]]; then
  echo "Warning: Detected host architecture '${ARCH}' (expected aarch64 on Raspberry Pi 5)."
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "${PYTHON_BIN}" >/dev/null 2>&1; then
  echo "Error: python3 not found." >&2
  exit 1
fi

echo "[1/5] Installing Linux I2C system packages (requires sudo)..."
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y i2c-tools python3-venv python3-pip
fi

echo "[2/5] Checking kernel I2C configuration..."
BOOT_CFG="/boot/firmware/config.txt"
if [[ ! -f "${BOOT_CFG}" && -f "/boot/config.txt" ]]; then
  BOOT_CFG="/boot/config.txt"
fi
if [[ -f "${BOOT_CFG}" ]]; then
  if ! grep -Eq '^\s*dtparam=i2c_arm=on' "${BOOT_CFG}"; then
    echo "Adding dtparam=i2c_arm=on to ${BOOT_CFG} (reboot required afterwards)"
    echo "dtparam=i2c_arm=on" | sudo tee -a "${BOOT_CFG}" >/dev/null
  fi
fi

if command -v modprobe >/dev/null 2>&1; then
  sudo modprobe i2c-dev || true
fi

echo "[3/5] Ensuring current user '${USER}' belongs to 'i2c' group..."
if getent group i2c >/dev/null 2>&1; then
  sudo usermod -aG i2c "${USER}" || true
fi

echo "[4/5] Creating Python virtual environment (.venv) and installing package..."
"${PYTHON_BIN}" -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --upgrade pip wheel
pip install -r requirements.txt
pip install -e .

echo "[5/5] Checking /dev/i2c-* buses..."
ls -l /dev/i2c-* || echo "No /dev/i2c-* nodes visible yet; reboot after enabling dtparam=i2c_arm=on."

echo ""
echo "Installation complete!"
echo "Next steps on Raspberry Pi:"
echo "  1. If i2c group or config.txt was modified, reboot: sudo reboot"
echo "  2. Verify BQ76952 responds at 0x08: i2cdetect -y 1"
echo "  3. Read live device identity: source .venv/bin/activate && python cli.py info --json"
echo "  4. Poll telemetry: python cli.py monitor --samples 5"
