# Raspberry Pi 5 Hardware Setup Guide (BQ76952 EVM)

## 1. Hardware Wiring (Raspberry Pi 5 <-> TI BQ76952 EVM)

1. Connect **3.3 V logic I²C** between Raspberry Pi 5 40-pin header and the BQ76952 EVM I²C header (ensure common **GND** and verify logic levels match 3.3 V / EVM I²C pull-up domain; never connect Raspberry Pi GPIO directly to 5 V or HV battery rails):
   - **Pin 3 (`GPIO 2` / SDA1)** -> BQ76952 EVM `SDA`
   - **Pin 5 (`GPIO 3` / SCL1)** -> BQ76952 EVM `SCL`
   - **Pin 6 / 9 / 14 (`GND`)** -> BQ76952 EVM `GND` / `VSS`
   - Pull-ups: Confirm 2.2 kΩ – 10 kΩ pull-ups to 3.3 V exist on SDA/SCL (BQ76952EVM includes onboard I²C pull-ups when configured for I²C).
2. Confirm the BQ76952 EVM is awake (`REG18` / `REG1` active, or press the EVM `WAKE` / `BOOT` button if coming out of `SHUTDOWN`). Note that default shipping configuration places the BQ76952 at **7-bit address `0x08`** (8-bit write `0x10`, 8-bit read `0x11`) with **CRC disabled** (`Comm Type = 0x00`), matching original [i2c.py](file:///e:/Project/BMS/Major/BQS%20REA/i2c.py).

## 2. Raspberry Pi OS (Bookworm / Trixie `aarch64`) Enablement

Run [install_raspberry_pi.sh](file:///e:/Project/BMS/Major/BQS%20REA/install_raspberry_pi.sh) or configure manually:

```bash
sudo apt-get update && sudo apt-get install -y i2c-tools python3-venv python3-pip
echo "dtparam=i2c_arm=on" | sudo tee -a /boot/firmware/config.txt
sudo usermod -aG i2c "$USER"
sudo reboot
```

Check clock-stretching / bus speed if experiencing NACKs or CRC noise:
- TI BQ76952 supports up to **400 kHz** Fast-Mode I²C with clock stretching. Raspberry Pi OS defaults to 100 kHz (`dtparam=i2c_arm=on`). Start at 100 kHz; if needed set `dtparam=i2c_arm_baudrate=100000` explicitly in `/boot/firmware/config.txt`.

## 3. Hardware Sanity Verification on Raspberry Pi

```bash
# Confirm /dev/i2c-1 node and permissions
ls -l /dev/i2c-1

# Confirm BQ76952 responds at 0x08
i2cdetect -y 1

# Non-destructive device check (read-only)
source .venv/bin/activate
python cli.py --bus 1 --addr 0x08 info --json
```

If CRC mode has already been switched on in Data Memory (`Comm Type = 0x08` or `0x1E`), pass `--crc` (or set `crc_enabled: true` in [config/raspberry_pi.yaml](file:///e:/Project/BMS/Major/BQS%20REA/config/raspberry_pi.yaml)).

## 4. Troubleshooting

- **`Permission denied` on `/dev/i2c-1`**: Log out and back in after `sudo usermod -aG i2c "$USER"`, or verify `groups` lists `i2c`.
- **`I2CNackError` / missing `0x08` in `i2cdetect`**: Check common GND, SDA/SCL continuity, EVM wake state (tap `WAKE` / apply pack charge pulse), or confirm `I2C Address` DM (`0x923A`) hasn't been changed from default (`0x00` -> `0x08` 7-bit).
- **`I2CCRCError`**: Toggle `--crc` to match chip `Comm Type`; check twisted pair wiring length and pull-up strength.
