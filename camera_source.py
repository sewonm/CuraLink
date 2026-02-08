"""
Camera source abstraction for vision pipeline.

Supports:
- Local webcam (cv2.VideoCapture with device index)
- Network stream (RTSP URL with reconnect logic)
- Video file (mp4/avi for demo mode with loop option)
"""

import cv2
import time
import logging
from abc import ABC, abstractmethod
from typing import Optional, Tuple
from dataclasses import dataclass

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class FrameInfo:
    """Metadata about a captured frame."""
    timestamp: float
    frame_number: int
    width: int
    height: int
    source_name: str


class CameraSource(ABC):
    """Abstract base class for camera sources."""

    def __init__(self, name: str):
        self.name = name
        self.frame_count = 0
        self.start_time = time.time()

    @abstractmethod
    def read(self) -> Tuple[bool, Optional[cv2.Mat], Optional[FrameInfo]]:
        """
        Read a frame from the source.

        Returns:
            (success, frame, frame_info) tuple
        """
        pass

    @abstractmethod
    def release(self):
        """Release resources."""
        pass

    @abstractmethod
    def is_opened(self) -> bool:
        """Check if source is open."""
        pass

    def get_fps(self) -> float:
        """Calculate actual FPS based on frames captured."""
        elapsed = time.time() - self.start_time
        return self.frame_count / elapsed if elapsed > 0 else 0.0


class WebcamSource(CameraSource):
    """Local webcam source using cv2.VideoCapture."""

    def __init__(self, device_index: int = 0):
        super().__init__(f"webcam_{device_index}")
        self.device_index = device_index
        self.cap = cv2.VideoCapture(device_index)

        if not self.cap.isOpened():
            raise RuntimeError(f"Could not open webcam at index {device_index}")

        # Set optimal FPS and buffer settings for smoother video
        self.cap.set(cv2.CAP_PROP_FPS, 60)  # Request 60 FPS (camera will use max available)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Minimize buffer latency

        # Get properties
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.nominal_fps = self.cap.get(cv2.CAP_PROP_FPS)

        logger.info(f"Opened webcam {device_index}: {self.width}x{self.height} @ {self.nominal_fps} FPS")

    def read(self) -> Tuple[bool, Optional[cv2.Mat], Optional[FrameInfo]]:
        ok, frame = self.cap.read()

        if ok:
            self.frame_count += 1
            info = FrameInfo(
                timestamp=time.time(),
                frame_number=self.frame_count,
                width=frame.shape[1],
                height=frame.shape[0],
                source_name=self.name
            )
            return True, frame, info

        return False, None, None

    def release(self):
        if self.cap:
            self.cap.release()
            logger.info(f"Released webcam {self.device_index}")

    def is_opened(self) -> bool:
        return self.cap.isOpened()


class RTSPSource(CameraSource):
    """
    RTSP network stream source with robust reconnect logic.

    Implements exponential backoff for reconnection attempts.
    """

    def __init__(
        self,
        url: str,
        max_fail_frames: int = 30,
        initial_backoff: float = 1.0,
        max_backoff: float = 30.0,
        backoff_multiplier: float = 2.0
    ):
        super().__init__(f"rtsp_{url.split('@')[-1] if '@' in url else url[-20:]}")
        self.url = url
        self.max_fail_frames = max_fail_frames
        self.initial_backoff = initial_backoff
        self.max_backoff = max_backoff
        self.backoff_multiplier = backoff_multiplier

        self.cap: Optional[cv2.VideoCapture] = None
        self.consecutive_failures = 0
        self.current_backoff = initial_backoff
        self.last_reconnect_attempt = 0.0

        self._connect()

    def _connect(self) -> bool:
        """Attempt to connect to RTSP stream."""
        logger.info(f"Connecting to RTSP stream: {self.url}")

        # Release existing connection if any
        if self.cap:
            self.cap.release()

        # Open with RTSP-specific flags
        self.cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)

        # Set buffer size to 1 to reduce latency
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

        if self.cap.isOpened():
            # Try to read a frame to verify connection
            ok, test_frame = self.cap.read()
            if ok:
                self.width = test_frame.shape[1]
                self.height = test_frame.shape[0]
                self.consecutive_failures = 0
                self.current_backoff = self.initial_backoff
                logger.info(f"Connected to RTSP: {self.width}x{self.height}")
                return True

        logger.warning(f"Failed to connect to RTSP stream")
        return False

    def _should_attempt_reconnect(self) -> bool:
        """Check if enough time has passed for reconnection attempt."""
        now = time.time()
        if now - self.last_reconnect_attempt >= self.current_backoff:
            return True
        return False

    def _reconnect(self) -> bool:
        """Attempt reconnection with exponential backoff."""
        if not self._should_attempt_reconnect():
            return False

        self.last_reconnect_attempt = time.time()
        logger.info(f"Attempting reconnect (backoff: {self.current_backoff:.1f}s)...")

        success = self._connect()

        if not success:
            # Increase backoff
            self.current_backoff = min(
                self.current_backoff * self.backoff_multiplier,
                self.max_backoff
            )
            logger.warning(f"Reconnect failed. Next attempt in {self.current_backoff:.1f}s")

        return success

    def read(self) -> Tuple[bool, Optional[cv2.Mat], Optional[FrameInfo]]:
        if not self.cap or not self.cap.isOpened():
            # Try to reconnect
            if self._reconnect():
                return self.read()  # Retry after successful reconnect
            return False, None, None

        ok, frame = self.cap.read()

        if ok:
            self.consecutive_failures = 0
            self.frame_count += 1
            info = FrameInfo(
                timestamp=time.time(),
                frame_number=self.frame_count,
                width=frame.shape[1],
                height=frame.shape[0],
                source_name=self.name
            )
            return True, frame, info
        else:
            self.consecutive_failures += 1

            # Check if we should attempt reconnect
            if self.consecutive_failures >= self.max_fail_frames:
                logger.warning(
                    f"Failed to read {self.consecutive_failures} consecutive frames. "
                    f"Attempting reconnect..."
                )
                self._reconnect()

            return False, None, None

    def release(self):
        if self.cap:
            self.cap.release()
            logger.info(f"Released RTSP stream")

    def is_opened(self) -> bool:
        return self.cap is not None and self.cap.isOpened()


class VideoFileSource(CameraSource):
    """
    Video file source for demo/testing.

    Supports looping and playback speed control.
    """

    def __init__(self, file_path: str, loop: bool = True, playback_speed: float = 1.0):
        super().__init__(f"file_{file_path.split('/')[-1]}")
        self.file_path = file_path
        self.loop = loop
        self.playback_speed = playback_speed
        self.cap = cv2.VideoCapture(file_path)

        if not self.cap.isOpened():
            raise RuntimeError(f"Could not open video file: {file_path}")

        # Get properties
        self.width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        self.height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        self.nominal_fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.total_frames = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.duration = self.total_frames / self.nominal_fps if self.nominal_fps > 0 else 0

        # For playback timing
        self.last_frame_time = time.time()
        self.frame_delay = (1.0 / self.nominal_fps) / self.playback_speed if self.nominal_fps > 0 else 0.033

        logger.info(
            f"Opened video file: {file_path}\n"
            f"  Resolution: {self.width}x{self.height}\n"
            f"  FPS: {self.nominal_fps}\n"
            f"  Frames: {self.total_frames}\n"
            f"  Duration: {self.duration:.1f}s\n"
            f"  Loop: {loop}, Speed: {playback_speed}x"
        )

    def read(self) -> Tuple[bool, Optional[cv2.Mat], Optional[FrameInfo]]:
        # Respect playback timing
        if self.playback_speed > 0:
            now = time.time()
            time_since_last = now - self.last_frame_time
            if time_since_last < self.frame_delay:
                time.sleep(self.frame_delay - time_since_last)
            self.last_frame_time = time.time()

        ok, frame = self.cap.read()

        if ok:
            self.frame_count += 1
            info = FrameInfo(
                timestamp=time.time(),
                frame_number=self.frame_count,
                width=frame.shape[1],
                height=frame.shape[0],
                source_name=self.name
            )
            return True, frame, info
        else:
            # End of file
            if self.loop:
                logger.info("Looping video file...")
                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                return self.read()  # Retry
            else:
                logger.info("Video file ended.")
                return False, None, None

    def release(self):
        if self.cap:
            self.cap.release()
            logger.info(f"Released video file: {self.file_path}")

    def is_opened(self) -> bool:
        return self.cap.isOpened()


def create_camera_source(
    source_type: str,
    device_index: int = 0,
    rtsp_url: str = "",
    file_path: str = "",
    loop: bool = True,
    playback_speed: float = 1.0
) -> CameraSource:
    """
    Factory function to create appropriate CameraSource.

    Args:
        source_type: "webcam", "rtsp", or "file"
        device_index: Webcam device index (for webcam)
        rtsp_url: RTSP URL (for rtsp)
        file_path: Video file path (for file)
        loop: Whether to loop video file
        playback_speed: Playback speed multiplier for video file

    Returns:
        CameraSource instance
    """
    source_type = source_type.lower()

    if source_type == "webcam":
        return WebcamSource(device_index=device_index)
    elif source_type == "rtsp":
        if not rtsp_url:
            raise ValueError("RTSP URL required for rtsp source type")
        return RTSPSource(url=rtsp_url)
    elif source_type == "file":
        if not file_path:
            raise ValueError("File path required for file source type")
        return VideoFileSource(file_path=file_path, loop=loop, playback_speed=playback_speed)
    else:
        raise ValueError(f"Unknown source type: {source_type}. Use 'webcam', 'rtsp', or 'file'")
