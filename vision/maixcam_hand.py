"""Runs ON a Sipeed MaixCAM / MaixCAM-Pro (MaixPy). Sends hand points and object boxes to the hand controller.

Wiring: MaixCAM UART0 TX -> ESP32 CAM_RX (GPIO18), MaixCAM RX -> CAM_TX (GPIO17), GND -> GND.
Output lines, 115200 baud (the controller adds its clock and forwards them to the PC):
    H x1 y1 x2 y2 ... x21 y21      21 hand points in MediaPipe order, image pixels
    O id x y w h                   one detected object: class id, box centre, box size

STATUS: written against the MaixPy v4 documentation (nn.HandLandmarks, nn.YOLOv5, uart.UART),
not yet run on a MaixCAM. See TESTING.md. Model paths are the ones MaixPy ships in /root/models.
"""
from maix import app, camera, nn, uart

hands = nn.HandLandmarks(model="/root/models/hand_landmarks.mud")
objects = nn.YOLOv5(model="/root/models/yolov5s.mud")       # COCO classes; retrain for your own objects
cam = camera.Camera(320, 224, hands.input_format())
link = uart.UART("/dev/ttyS0", 115200)

while not app.need_exit():
    img = cam.read()
    found = hands.detect(img, conf_th=0.7, iou_th=0.45, conf_th2=0.8)
    if found:
        pts = found[0].points
        # points end with 21 keypoints as x, y, z (z is relative depth); take x and y of each
        kp = pts[-63:]
        if len(kp) == 63:
            xy = []
            for k in range(21):
                xy += [str(int(kp[3 * k])), str(int(kp[3 * k + 1]))]
            link.write_str("H " + " ".join(xy) + "\n")
    for o in objects.detect(img, conf_th=0.5, iou_th=0.45)[:1]:
        link.write_str("O %d %d %d %d %d\n" % (o.class_id, o.x + o.w // 2, o.y + o.h // 2, o.w, o.h))
