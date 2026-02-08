#!/usr/bin/env python3
"""
Camera source test script.

Tests camera sources and displays:
- FPS (actual capture rate)
- Resolution
- Latency estimate (for RTSP)
- Frame drop statistics
"""

import argparse
import cv2
import time
import numpy as np
from collections import deque
from camera_source import create_camera_source


class PerformanceMonitor:
    """Monitor camera performance metrics."""

    def __init__(self, window_size: int = 30):
        self.window_size = window_size
        self.frame_times = deque(maxlen=window_size)
        self.read_times = deque(maxlen=window_size)

        self.total_frames = 0
        self.dropped_frames = 0
        self.start_time = time.time()

    def record_frame(self, read_duration: float):
        """Record a successful frame read."""
        now = time.time()
        self.frame_times.append(now)
        self.read_times.append(read_duration)
        self.total_frames += 1

    def record_drop(self):
        """Record a dropped frame."""
        self.dropped_frames += 1

    def get_fps(self) -> float:
        """Calculate instantaneous FPS over the window."""
        if len(self.frame_times) < 2:
            return 0.0

        time_span = self.frame_times[-1] - self.frame_times[0]
        if time_span == 0:
            return 0.0

        return (len(self.frame_times) - 1) / time_span

    def get_average_fps(self) -> float:
        """Calculate average FPS since start."""
        elapsed = time.time() - self.start_time
        if elapsed == 0:
            return 0.0
        return self.total_frames / elapsed

    def get_read_latency_ms(self) -> float:
        """Get average frame read latency in milliseconds."""
        if not self.read_times:
            return 0.0
        return np.mean(self.read_times) * 1000

    def get_drop_rate(self) -> float:
        """Get frame drop rate as percentage."""
        total_attempts = self.total_frames + self.dropped_frames
        if total_attempts == 0:
            return 0.0
        return (self.dropped_frames / total_attempts) * 100

    def get_stats(self) -> dict:
        """Get all statistics."""
        return {
            "fps": self.get_fps(),
            "avg_fps": self.get_average_fps(),
            "read_latency_ms": self.get_read_latency_ms(),
            "drop_rate": self.get_drop_rate(),
            "total_frames": self.total_frames,
            "dropped_frames": self.dropped_frames,
            "uptime_s": time.time() - self.start_time
        }


def draw_stats_overlay(frame: np.ndarray, stats: dict, resolution: tuple, source_name: str) -> np.ndarray:
    """Draw performance statistics on frame."""
    overlay = frame.copy()

    # Semi-transparent background
    cv2.rectangle(overlay, (10, 10), (400, 220), (0, 0, 0), -1)
    cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

    # Text parameters
    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.6
    thickness = 2
    color = (0, 255, 0)  # Green
    y_offset = 35
    line_height = 25

    # Draw stats
    lines = [
        f"Source: {source_name}",
        f"Resolution: {resolution[0]}x{resolution[1]}",
        f"FPS (inst): {stats['fps']:.1f}",
        f"FPS (avg):  {stats['avg_fps']:.1f}",
        f"Read Latency: {stats['read_latency_ms']:.1f} ms",
        f"Drop Rate: {stats['drop_rate']:.2f}%",
        f"Frames: {stats['total_frames']} ({stats['dropped_frames']} dropped)",
        f"Uptime: {stats['uptime_s']:.1f}s"
    ]

    for i, line in enumerate(lines):
        y = y_offset + i * line_height
        cv2.putText(frame, line, (20, y), font, font_scale, color, thickness, cv2.LINE_AA)

    return frame


def test_camera_source(source_type: str, **kwargs):
    """Test a camera source and display performance metrics."""

    print(f"\n{'='*60}")
    print(f"Testing Camera Source: {source_type}")
    print(f"{'='*60}\n")

    # Create camera source
    camera_source = create_camera_source(source_type, **kwargs)

    # Wait for connection
    print("Waiting for camera connection...")
    max_wait = 5.0
    wait_start = time.time()

    while not camera_source.is_opened() and (time.time() - wait_start) < max_wait:
        time.sleep(0.1)

    if not camera_source.is_opened():
        print("ERROR: Failed to open camera source")
        return

    print("Camera connected!\n")

    # Create performance monitor
    monitor = PerformanceMonitor(window_size=30)

    # Get initial frame to determine resolution
    resolution = None
    for _ in range(10):  # Try a few times
        ok, frame, frame_info = camera_source.read()
        if ok and frame is not None:
            resolution = (frame.shape[1], frame.shape[0])
            break
        time.sleep(0.1)

    if resolution is None:
        print("ERROR: Could not read initial frame")
        camera_source.release()
        return

    print(f"Resolution: {resolution[0]}x{resolution[1]}")
    print(f"\nPress 'q' to quit, 's' to save screenshot\n")

    screenshot_count = 0

    try:
        while True:
            read_start = time.time()
            ok, frame, frame_info = camera_source.read()
            read_duration = time.time() - read_start

            if ok and frame is not None:
                monitor.record_frame(read_duration)

                # Get stats
                stats = monitor.get_stats()

                # Draw overlay
                display_frame = draw_stats_overlay(
                    frame,
                    stats,
                    resolution,
                    camera_source.name
                )

                # Show frame
                cv2.imshow("Camera Source Test", display_frame)

                # Print stats every 60 frames
                if monitor.total_frames % 60 == 0:
                    print(f"[Frame {stats['total_frames']}] "
                          f"FPS: {stats['fps']:.1f} | "
                          f"Latency: {stats['read_latency_ms']:.1f}ms | "
                          f"Drops: {stats['drop_rate']:.2f}%")
            else:
                monitor.record_drop()
                # Don't spam on drops
                if monitor.dropped_frames % 30 == 1:
                    print(f"WARNING: Frame read failed ({monitor.dropped_frames} total drops)")

            # Handle keyboard
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
            elif key == ord('s') and frame is not None:
                filename = f"screenshot_{screenshot_count:03d}.png"
                cv2.imwrite(filename, frame)
                print(f"Saved screenshot: {filename}")
                screenshot_count += 1

    except KeyboardInterrupt:
        print("\nInterrupted by user")

    finally:
        # Final stats
        final_stats = monitor.get_stats()
        print(f"\n{'='*60}")
        print("Final Statistics:")
        print(f"{'='*60}")
        print(f"Total Frames:     {final_stats['total_frames']}")
        print(f"Dropped Frames:   {final_stats['dropped_frames']}")
        print(f"Drop Rate:        {final_stats['drop_rate']:.2f}%")
        print(f"Average FPS:      {final_stats['avg_fps']:.1f}")
        print(f"Avg Read Latency: {final_stats['read_latency_ms']:.1f} ms")
        print(f"Uptime:           {final_stats['uptime_s']:.1f} seconds")
        print(f"{'='*60}\n")

        # Cleanup
        camera_source.release()
        cv2.destroyAllWindows()


def main():
    parser = argparse.ArgumentParser(
        description="Test camera sources and measure performance",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test local webcam
  python test_camera.py --source webcam --index 0

  # Test iPhone via RTSP
  python test_camera.py --source rtsp --url "rtsp://192.168.1.100:8554/live"

  # Test video file
  python test_camera.py --source file --path demo.mp4 --loop
        """
    )

    parser.add_argument(
        "--source",
        type=str,
        required=True,
        choices=["webcam", "rtsp", "file"],
        help="Camera source type"
    )

    parser.add_argument(
        "--index",
        type=int,
        default=0,
        help="Webcam device index (default: 0)"
    )

    parser.add_argument(
        "--url",
        type=str,
        default="",
        help="RTSP stream URL (required for --source rtsp)"
    )

    parser.add_argument(
        "--path",
        type=str,
        default="",
        help="Video file path (required for --source file)"
    )

    parser.add_argument(
        "--loop",
        action="store_true",
        help="Loop video file"
    )

    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Playback speed for video file (default: 1.0)"
    )

    args = parser.parse_args()

    # Validate
    if args.source == "rtsp" and not args.url:
        parser.error("--url is required for rtsp source")
    if args.source == "file" and not args.path:
        parser.error("--path is required for file source")

    # Build kwargs
    kwargs = {
        "device_index": args.index,
        "rtsp_url": args.url,
        "file_path": args.path,
        "loop": args.loop,
        "playback_speed": args.speed
    }

    try:
        test_camera_source(args.source, **kwargs)
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        exit(1)


if __name__ == "__main__":
    main()
