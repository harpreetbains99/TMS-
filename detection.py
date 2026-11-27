from ultralytics import YOLO
import cv2

model = YOLO("yolo11n.pt")

def detect_vehicles(video_path):

    cap = cv2.VideoCapture(video_path)

    while cap.isOpened():

        ret, frame = cap.read()

        if not ret:
            break

        results = model(frame)

        for result in results:
            for box in result.boxes:

                class_id = int(box.cls[0])
                name = model.names[class_id]

                if name in ["car", "bus", "truck", "motorcycle"]:
                    print("Vehicle:", name)

        cv2.imshow("Traffic Detection", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()