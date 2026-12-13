"""The free vision option: a USB webcam on the PC with Google's MediaPipe Hand Landmarker.

    pip install mediapipe opencv-python
    download hand_landmarker.task from the MediaPipe Hand Landmarker page
    python vision/webcam_mediapipe.py --model hand_landmarker.task           (shows what it sees)

Use it with the real hand by passing it to SerialBody:
    from vision.webcam_mediapipe import WebcamHands
    body = SerialBody("COM5", vision=WebcamHands("hand_landmarker.task"))

It returns the same 21 points as the simulator's camera (x, y in pixels, z as relative depth), so the
AI's vision code is unchanged. STATUS: not yet run here (mediapipe is not installed); see TESTING.md.
"""
import argparse
import threading
import time


class WebcamHands:
    def __init__(self, model_path, camera_index=0, width=640, height=480):
        import cv2
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision

        self.cv2, self.mp = cv2, mp
        options = vision.HandLandmarkerOptions(base_options=BaseOptions(model_asset_path=model_path),
                                               running_mode=vision.RunningMode.VIDEO, num_hands=1)
        self.detector = vision.HandLandmarker.create_from_options(options)
        self.cap = cv2.VideoCapture(camera_index)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self.size = (width, height)
        self.points = None
        self.frame = None
        self.alive = True
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        t0 = time.monotonic()
        while self.alive:
            ok, frame = self.cap.read()
            if not ok:
                time.sleep(0.01)
                continue
            rgb = self.cv2.cvtColor(frame, self.cv2.COLOR_BGR2RGB)
            image = self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb)
            result = self.detector.detect_for_video(image, int((time.monotonic() - t0) * 1000))
            w, h = frame.shape[1], frame.shape[0]
            if result.hand_landmarks:
                # MediaPipe z is roughly on the same scale as x; turn it into pixels too
                self.points = [(p.x * w, p.y * h, p.z * w) for p in result.hand_landmarks[0]]
            else:
                self.points = None
            self.frame = frame

    def hand(self):
        """21 (x, y, depth) points of the first hand in view, or None."""
        return self.points

    def close(self):
        self.alive = False
        self.cap.release()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--camera", type=int, default=0)
    a = p.parse_args()
    cam = WebcamHands(a.model, a.camera)
    import cv2
    while True:
        frame = cam.frame
        if frame is not None:
            frame = frame.copy()
            for x, y, _ in cam.hand() or []:
                cv2.circle(frame, (int(x), int(y)), 4, (0, 200, 255), -1)
            cv2.imshow("hand points (q to quit)", frame)
        if cv2.waitKey(10) & 0xFF == ord("q"):
            break
    cam.close()


if __name__ == "__main__":
    main()
