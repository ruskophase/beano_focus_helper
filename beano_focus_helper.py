#!/usr/bin/env python3
"""Simple focus helper for Raspberry Pi cameras.

Shows a live camera feed and a separate focus-metric plot window.
"""

import argparse
import collections
import os
import sys
import time

import cv2
import numpy as np
import matplotlib
import matplotlib.pyplot as plt

try:
    from picamera2 import Picamera2
except Exception:
    Picamera2 = None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Live focus helper: camera feed + focus metric plot"
    )
    parser.add_argument(
        "--camera-id",
        type=int,
        default=0,
        choices=[0, 1],
        help="Camera ID (0 or 1). Default: 0",
    )
    parser.add_argument("--width", type=int, default=1280, help="Capture width")
    parser.add_argument("--height", type=int, default=720, help="Capture height")
    parser.add_argument("--fps", type=int, default=30, help="Requested FPS")
    parser.add_argument(
        "--avg-frames",
        type=int,
        default=5,
        help="Number of recent frames to average for the focus metric",
    )
    parser.add_argument(
        "--plot-points",
        type=int,
        default=200,
        help="Number of points to keep in the plot history",
    )
    parser.add_argument(
        "--plot-update",
        type=int,
        default=2,
        help="Update plot every N frames",
    )
    parser.add_argument(
        "--flip-vertical",
        type=int,
        choices=[0, 1],
        default=1,
        help="Flip the image vertically (0 or 1). Default: 1",
    )
    return parser.parse_args()


def focus_metric(gray: np.ndarray) -> float:
    # Variance of Laplacian is a common focus measure.
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    return float(lap.var())


def open_camera_opencv(args: argparse.Namespace) -> cv2.VideoCapture:
    cap = cv2.VideoCapture(args.camera_id, cv2.CAP_V4L2)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, args.width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, args.height)
    cap.set(cv2.CAP_PROP_FPS, args.fps)
    return cap


def open_camera_picamera2(args: argparse.Namespace) -> Picamera2:
    picam = Picamera2(camera_num=args.camera_id)
    config = picam.create_video_configuration(
        main={"size": (args.width, args.height), "format": "BGR888"}
    )
    picam.configure(config)
    picam.start()
    return picam


def main() -> int:
    args = parse_args()

    use_picamera2 = Picamera2 is not None
    camera = None

    if os.environ.get("DISPLAY"):
        matplotlib.use("TkAgg", force=True)
    else:
        matplotlib.use("Agg", force=True)
        print(
            "No DISPLAY found; running in headless mode (plot window disabled).",
            file=sys.stderr,
        )

    if use_picamera2:
        try:
            camera = open_camera_picamera2(args)
        except Exception as exc:
            print(f"Picamera2 failed to open: {exc}", file=sys.stderr)
            use_picamera2 = False

    if not use_picamera2:
        camera = open_camera_opencv(args)
        if not camera.isOpened():
            print(f"Failed to open camera {args.camera_id}", file=sys.stderr)
            return 1
    plt.ion()
    fig = None
    ax = None
    line = None
    if os.environ.get("DISPLAY"):
        fig, ax = plt.subplots()
        fig.canvas.manager.set_window_title("Focus Metric")
        ax.set_title("Focus Metric (higher is sharper)")
        ax.set_xlabel("Frame")
        ax.set_ylabel("Focus")

    x_vals = collections.deque(maxlen=args.plot_points)
    y_vals = collections.deque(maxlen=args.plot_points)
    avg_buffer = collections.deque(maxlen=max(1, args.avg_frames))

    if ax is not None:
        (line,) = ax.plot([], [], color="#1f77b4", linewidth=2)
        ax.grid(True, alpha=0.2)

    frame_idx = 0
    last_plot_update = time.time()

    try:
        while True:
            if use_picamera2:
                frame = camera.capture_array()
                ret = frame is not None
            else:
                ret, frame = camera.read()

            if not ret or frame is None:
                print("Failed to read frame", file=sys.stderr)
                break

            if args.flip_vertical == 1:
                frame = cv2.flip(frame, 0)

            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            metric = focus_metric(gray)
            avg_buffer.append(metric)
            metric_avg = float(np.mean(avg_buffer))

            cv2.putText(
                frame,
                f"Focus: {metric_avg:,.1f}",
                (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                (0, 255, 0),
                2,
                cv2.LINE_AA,
            )
            cv2.putText(
                frame,
                "Press 'q' to quit",
                (20, 80),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2,
                cv2.LINE_AA,
            )

            cv2.imshow("Camera", frame)

            if frame_idx % args.plot_update == 0 and ax is not None:
                x_vals.append(frame_idx)
                y_vals.append(metric_avg)

                line.set_data(list(x_vals), list(y_vals))
                if len(x_vals) > 1:
                    ax.set_xlim(min(x_vals), max(x_vals))
                if y_vals:
                    y_min = min(y_vals)
                    y_max = max(y_vals)
                    if y_min == y_max:
                        y_min -= 1
                        y_max += 1
                    ax.set_ylim(y_min * 0.9, y_max * 1.1)

                fig.canvas.draw()
                fig.canvas.flush_events()
                last_plot_update = time.time()

            frame_idx += 1

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break

            # Keep matplotlib responsive if OpenCV blocks
            if ax is not None and time.time() - last_plot_update > 0.5:
                fig.canvas.draw()
                fig.canvas.flush_events()
                last_plot_update = time.time()

            if cv2.getWindowProperty("Camera", cv2.WND_PROP_VISIBLE) < 1:
                break

    finally:
        if use_picamera2:
            camera.stop()
        else:
            camera.release()
        cv2.destroyAllWindows()
        if fig is not None:
            plt.close(fig)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
