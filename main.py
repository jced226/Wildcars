
import os
os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH", None)
os.environ.pop("QT_QPA_FONTDIR", None)

import cv2
import json
import numpy as np
import subprocess
from pathlib import Path
from pupil_apriltags import Detector
import RPi.GPIO as GPIO
import time
import threading
from flask import Flask, Response

app = Flask(__name__)

latest_frame = None
frame_lock = threading.Lock()


@app.route("/")
def index():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Robot Vision System</title>
    </head>
    <body style="background-color:#222; color:white; text-align:center;">
        <h1>Robot Vision System</h1>
        <img src="/video_feed" style="width:90%; max-width:960px;">
    </body>
    </html>
    """


@app.route("/video_feed")
def video_feed():

    def generate():

        while True:

            with frame_lock:
                frame = latest_frame.copy() if latest_frame is not None else None

            if frame is None:
                time.sleep(0.05)
                continue

            success, buffer = cv2.imencode(
                ".jpg",
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 80]
            )

            if not success:
                continue

            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" +
                buffer.tobytes() +
                b"\r\n"
            )

    return Response(
        generate(),
        mimetype="multipart/x-mixed-replace; boundary=frame"
    )


def start_video_server():

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        threaded=True,
        use_reloader=False
    )


# BCM GPIO pin numbering
GPIO.setmode(GPIO.BCM)

# Set each output in
Greenflag_pin = 23
Apriltag_pin = 24

GPIO.setup(Greenflag_pin, GPIO.OUT, initial=GPIO.LOW)
GPIO.setup(Apriltag_pin, GPIO.OUT, initial=GPIO.LOW)

# Configure the Camera
W, H = 640, 480


camera = subprocess.Popen(
    [
        "rpicam-vid",
        "--timeout", "0",
        "--width", str(W),
        "--height", str(H),
        "--framerate", "30",
        "--codec", "mjpeg",
        "--nopreview",
        "--output", "-"
    ],
    stdout=subprocess.PIPE,
    stderr=None,
    bufsize=0
)

# Read one JPEG frame from the rpicam-vid MJPEG stream.
def get_camera_frame():

    if camera.stdout is None:
        return None

    data = bytearray()

    # Find the beginning of a JPEG frame.
    while True:
        byte = camera.stdout.read(1)

        if not byte:
            return None

        data.append(byte[0])

        if len(data) >= 2 and data[-2:] == b'\xff\xd8':
            break

    # Read until the end of the JPEG frame.
    while True:
        byte = camera.stdout.read(1)

        if not byte:
            return None

        data.append(byte[0])

        if len(data) >= 2 and data[-2:] == b'\xff\xd9':
            break

    frame = cv2.imdecode(
        np.frombuffer(data, dtype=np.uint8),
        cv2.IMREAD_COLOR
    )

    return frame

# Configure for Starting Flag Detection
lower_green = np.array([35, 52, 72], dtype=np.uint8)
upper_green = np.array([85, 255, 255], dtype=np.uint8)

initial_y = None

movement_threshold = 175
minimum_green_area = 500

flag_triggered = False

# Configuration for Apriltags
TAG_FAMILY = "tagStandard41h12"

tag_detector = Detector(
    families=TAG_FAMILY,
    nthreads=2,
    quad_decimate=1.0,
    quad_sigma=0.0,
    refine_edges=1,
    decode_sharpening=0.25
)

IMAGE_DIR = Path(__file__).resolve().parent
REFERENCE_FILE = IMAGE_DIR / "reference_tag.json"

reference_id = None

reference_saved = False
searching_for_match = False
match_found = False

missing_frames = 0
REQUIRED_MISSING_FRAMES = 5

# Start Flask streaming server
stream_thread = threading.Thread(
    target=start_video_server,
    daemon=True
)

stream_thread.start()

try:

    while True:

        # Get the camera frame
        frame = get_camera_frame()

        if frame is None:

            print("Could not read from the Arducam.")
            break

        frame = cv2.rotate(frame, cv2.ROTATE_180)

        # Start of Detecting the Start Flag
        flag_status = "Searching for green flag"

        if not flag_triggered:

            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

            mask = cv2.inRange(
                hsv,
                lower_green,
                upper_green
            )

            mask = cv2.morphologyEx(
                mask,
                cv2.MORPH_OPEN,
                np.ones((5, 5), np.uint8)
            )

            contours, _ = cv2.findContours(
                mask,
                cv2.RETR_EXTERNAL,
                cv2.CHAIN_APPROX_SIMPLE
            )

            largest_contour = None
            largest_area = 0

            for contour in contours:

                area = cv2.contourArea(contour)

                if area > largest_area and area > minimum_green_area:
                    largest_area = area
                    largest_contour = contour

            if largest_contour is not None:

                x, y, w, h = cv2.boundingRect(largest_contour)

                cx = x + w // 2
                cy = y + h // 2

                current_position = (cx, cy)

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (0, 255, 0),
                    2
                )

                cv2.circle(
                    frame,
                    current_position,
                    6,
                    (0, 0, 255),
                    -1
                )

                if initial_y is None:
                    initial_y = cy

                upward_movement = initial_y - cy

                if (
                    largest_contour is not None
                    and largest_area >= minimum_green_area
                    and upward_movement >= movement_threshold
                ):

                    flag_triggered = True

                    GPIO.output(Greenflag_pin, GPIO.HIGH)
                    print("GREEN FLAG DETECTED!")
                    flag_status = "GREEN FLAG DETECTED!"
                    time.sleep(5)
                    GPIO.output(Greenflag_pin, GPIO.LOW)

                else:

                    flag_status = (
                        f"Tracking flag: {upward_movement} px upward"
                    )

                cv2.putText(
                    frame,
                    f"Flag Position: ({cx}, {cy})",
                    (10, 90),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 0),
                    2
                )

            else:
                flag_status = "No green flag detected"
        else:
            flag_status = "GREEN FLAG DETECTED!"


        gray = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2GRAY
        )

        detections = tag_detector.detect(gray)

        current_ids = {
            tag.tag_id for tag in detections
        }


        # Save the first AprilTag detected.
        if not reference_saved and detections:

            reference_id = detections[0].tag_id

            reference_data = {
                "reference_id": reference_id,
                "tag_family": TAG_FAMILY
            }

            with open(REFERENCE_FILE, "w") as file:

                json.dump(
                    reference_data,
                    file,
                    indent=4
                )

            reference_saved = True

            print("\nFIRST APRILTAG SAVED!")
            print(f"Reference ID: {reference_id}")


        # Wait for the reference tag to disappear.
        elif reference_saved and not searching_for_match and not match_found:

            if reference_id not in current_ids:

                missing_frames += 1

            else:

                missing_frames = 0

            if missing_frames >= REQUIRED_MISSING_FRAMES:

                searching_for_match = True

                print("Searching for the reference AprilTag again...")


        # Search for the reference tag again.
        elif searching_for_match and not match_found:

            if reference_id in current_ids:

                match_found = True

                print("\nAPRILTAG MATCH FOUND")
                print(f"Matching AprilTag ID: {reference_id}")

                GPIO.output(Apriltag_pin, GPIO.HIGH)
                time.sleep(5)
                GPIO.output(Apriltag_pin, GPIO.LOW)

                # Terminal alert on Linux.
                print("\a", end="", flush=True)


        for tag in detections:

            corners = tag.corners.astype(int)

            center = tuple(
                tag.center.astype(int)
            )

            # Draw AprilTag outline.
            for i in range(4):

                cv2.line(
                    frame,
                    tuple(corners[i]),
                    tuple(corners[(i + 1) % 4]),
                    (255, 0, 0),
                    2
                )

            # Draw AprilTag center.
            cv2.circle(
                frame,
                center,
                5,
                (0, 0, 255),
                -1
            )

            # Display AprilTag ID.
            cv2.putText(
                frame,
                f"ID: {tag.tag_id}",
                (center[0] + 10, center[1]),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 0, 0),
                2
            )

        if match_found:

            tag_status = f"APRILTAG MATCH FOUND: ID {reference_id}"

        elif searching_for_match:

            tag_status = f"Searching for AprilTag ID {reference_id}"

        elif reference_saved:

            tag_status = f"Reference AprilTag Saved: ID {reference_id}"

        else:

            tag_status = "Waiting for First AprilTag"


        # Green flag status.
        cv2.putText(
            frame,
            flag_status,
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 0, 255) if flag_triggered else (255, 255, 255),
            2
        )

        # AprilTag status.
        cv2.putText(
            frame,
            tag_status,
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            tag_status,
            (10, 60),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (0, 255, 255),
            2
        )

        with frame_lock:
            latest_frame = frame.copy()

        # Display live camera feed
        #cv2.imshow("Vision System", frame)

        #if cv2.waitKey(1) & 0xFF == ord("q"):
            #break

finally:

    if camera.poll() is None:
        camera.terminate()

    camera.wait()
    #cv2.destroyAllWindows()

    GPIO.output(Greenflag_pin, GPIO.LOW)
    GPIO.output(Apriltag_pin, GPIO.LOW)
    GPIO.cleanup()
