# beano_focus_helper

Live focus helper for Raspberry Pi 5 Desktop. It shows:
- a live camera feed (OpenCV window)
- a separate plot window with a focus metric over time (higher = sharper)

The focus metric is the variance of the Laplacian and is averaged across the
last few frames to reduce noise.

## Requirements

- Python 3.10+
- OpenCV, NumPy, Matplotlib
- Picamera2 (for CSI cameras)

Install (system-wide):

```bash
sudo apt-get install -y python3-opencv python3-numpy python3-matplotlib python3-tk python3-picamera2
```

## Usage

```bash
python3 beano_focus_helper.py --camera-id 0
```

If running from SSH but displaying on the Pi desktop:

```bash
DISPLAY=:0 XAUTHORITY=/home/user/.Xauthority python3 beano_focus_helper.py --camera-id 0
```

Common options:

```bash
python3 beano_focus_helper.py \
  --camera-id 1 \
  --width 1920 --height 1080 --fps 30 \
  --avg-frames 7 --plot-points 300 --plot-update 2 \
  --flip-vertical 1
```

Controls:
- Press `q` in the camera window to quit.

## Notes

- If you have multiple cameras, use `--camera-id 0` or `--camera-id 1`.
- Vertical flip is enabled by default (`--flip-vertical 1`).
- If the plot window does not appear, ensure you have a full desktop session
  and `python3-tk` installed.
- For CSI cameras, Picamera2 is preferred. The app will use it automatically
  if installed.
