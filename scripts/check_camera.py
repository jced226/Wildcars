from subsystems.vision.camera import PiCamera
from subsystems.vision.vision_system import VisionSystem


def main():
    import cv2

    camera = PiCamera()
    vision = VisionSystem()
    try:
        camera.open()
        while True:
            frame = camera.read()
            if frame is None:
                raise RuntimeError("Camera stream ended")
            print(vision.process(frame))
            cv2.imshow("Wildcars vision", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    finally:
        camera.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
