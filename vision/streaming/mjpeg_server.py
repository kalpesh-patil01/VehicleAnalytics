"""Tiny MJPEG server (standard library only) used to show the annotated
detection video in the browser:  http://<host>:<port>/video_feed
"""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2


class FrameBuffer:
    """Holds the latest JPEG frame and wakes up viewers when a new one arrives."""

    def __init__(self):
        self._cond = threading.Condition()
        self._jpeg = None
        self._version = 0

    def publish(self, frame, quality=80):
        ok, buffer = cv2.imencode(
            ".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        )
        if not ok:
            return
        with self._cond:
            self._jpeg = buffer.tobytes()
            self._version += 1
            self._cond.notify_all()

    def wait_for_next(self, last_version, timeout=2.0):
        with self._cond:
            self._cond.wait_for(lambda: self._version != last_version, timeout)
            return self._jpeg, self._version


def _make_handler(frame_buffer):
    class StreamHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path.split("?")[0] != "/video_feed":
                self.send_error(404)
                return

            self.send_response(200)
            self.send_header("Age", "0")
            self.send_header("Cache-Control", "no-cache, private")
            self.send_header("Pragma", "no-cache")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header(
                "Content-Type", "multipart/x-mixed-replace; boundary=frame"
            )
            self.end_headers()

            last_version = -1
            try:
                while True:
                    jpeg, version = frame_buffer.wait_for_next(last_version)
                    if jpeg is None or version == last_version:
                        continue
                    last_version = version

                    self.wfile.write(b"--frame\r\n")
                    self.wfile.write(b"Content-Type: image/jpeg\r\n")
                    self.wfile.write(
                        f"Content-Length: {len(jpeg)}\r\n\r\n".encode()
                    )
                    self.wfile.write(jpeg)
                    self.wfile.write(b"\r\n")
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # browser closed the tab

        def log_message(self, *args):
            pass  # keep the console clean

    return StreamHandler


def start_stream_server(frame_buffer, host="0.0.0.0", port=5000):
    server = ThreadingHTTPServer((host, port), _make_handler(frame_buffer))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server
