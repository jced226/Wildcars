import subprocess
from config.vision_config import FRAME_HEIGHT, FRAME_WIDTH


class PiCamera:
    """Explicit lifecycle for the team's rpicam-vid MJPEG camera input."""

    def __init__(self):
        self.process = None

    def open(self):
        if self.process is not None:
            raise RuntimeError("Camera already open")
        self.process = subprocess.Popen(
            ["rpicam-vid", "--timeout", "0", "--width", str(FRAME_WIDTH),
             "--height", str(FRAME_HEIGHT), "--framerate", "30", "--codec",
             "mjpeg", "--nopreview", "--output", "-"],
            stdout=subprocess.PIPE, bufsize=0,
        )

    def read(self):
        import cv2
        import numpy as np

        if self.process is None or self.process.stdout is None:
            raise RuntimeError("Open the camera before reading")
        data = bytearray()
        while data[-2:] != b"\xff\xd8":
            byte = self.process.stdout.read(1)
            if not byte:
                return None
            data.extend(byte)
        while data[-2:] != b"\xff\xd9":
            byte = self.process.stdout.read(1)
            if not byte:
                return None
            data.extend(byte)
        return cv2.imdecode(np.frombuffer(data, dtype=np.uint8), cv2.IMREAD_COLOR)

    def close(self):
        if self.process is None:
            return
        if self.process.poll() is None:
            self.process.terminate()
        try:
            self.process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()
        if self.process.stdout:
            self.process.stdout.close()
        self.process = None
