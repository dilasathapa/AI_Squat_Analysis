
import os
import cv2
import mediapipe as mp
import numpy as np

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(
    BASE_DIR, "models", "pose_landmarker_lite.task"
)

# Landmark indices from the MediaPipe 33-point pose model.
LANDMARKS = {
    "nose": 0,
    "left_ear": 7,
    "right_ear": 8,
    "left_shoulder": 11,
    "right_shoulder": 12,
    "left_elbow": 13,
    "right_elbow": 14,
    "left_wrist": 15,
    "right_wrist": 16,
    "left_hip": 23,
    "right_hip": 24,
    "left_knee": 25,
    "right_knee": 26,
    "left_ankle": 27,
    "right_ankle": 28,
    "left_heel": 29,
    "right_heel": 30,
    "left_foot_index": 31,
    "right_foot_index": 32,
}

CONNECTIONS = [
    (11, 12),
    (11, 13), (13, 15),
    (12, 14), (14, 16),
    (11, 23), (12, 24),
    (23, 24),
    (23, 25), (25, 27),
    (24, 26), (26, 28),
    (27, 29), (28, 30),
    (29, 31), (30, 32),
]


def calculate_angle(a, b, c):
    """Calculate the angle ABC in degrees."""
    a = np.array(a, dtype=float)
    b = np.array(b, dtype=float)
    c = np.array(c, dtype=float)

    ba = a - b
    bc = c - b

    denominator = np.linalg.norm(ba) * np.linalg.norm(bc)

    if denominator == 0:
        return None

    cosine = np.dot(ba, bc) / denominator
    cosine = np.clip(cosine, -1.0, 1.0)

    return round(float(np.degrees(np.arccos(cosine))), 2)


def get_point(landmarks, name):
    landmark = landmarks[LANDMARKS[name]]

    return (
        landmark.x,
        landmark.y,
    )


def extract_landmarks(pose_landmarks, width, height):
    """Convert detected landmarks into useful JSON data."""
    result = {}

    for name, index in LANDMARKS.items():
        landmark = pose_landmarks[index]

        result[name] = {
            "x": round(landmark.x, 5),
            "y": round(landmark.y, 5),
            "z": round(landmark.z, 5),
            "visibility": round(
                getattr(landmark, "visibility", 0.0), 4
            ),
            "visible": (
                getattr(landmark, "visibility", 0.0) >= 0.5
            ),
            "pixel_x": int(landmark.x * width),
            "pixel_y": int(landmark.y * height),
        }

    return result


def calculate_measurements(landmarks):
    """Calculate joint angles only when the required landmarks are reliable."""

    def reliable(*names):
        return all(
            landmarks[name]["visible"]
            for name in names
        )

    measurements = {}

    if reliable("left_hip", "left_knee", "left_ankle"):
        measurements["left_knee_angle"] = calculate_angle(
            get_point_from_data(landmarks, "left_hip"),
            get_point_from_data(landmarks, "left_knee"),
            get_point_from_data(landmarks, "left_ankle"),
        )

    if reliable("right_hip", "right_knee", "right_ankle"):
        measurements["right_knee_angle"] = calculate_angle(
            get_point_from_data(landmarks, "right_hip"),
            get_point_from_data(landmarks, "right_knee"),
            get_point_from_data(landmarks, "right_ankle"),
        )

    if reliable("left_shoulder", "left_hip", "left_knee"):
        measurements["left_hip_angle"] = calculate_angle(
            get_point_from_data(landmarks, "left_shoulder"),
            get_point_from_data(landmarks, "left_hip"),
            get_point_from_data(landmarks, "left_knee"),
        )

    if reliable("right_shoulder", "right_hip", "right_knee"):
        measurements["right_hip_angle"] = calculate_angle(
            get_point_from_data(landmarks, "right_shoulder"),
            get_point_from_data(landmarks, "right_hip"),
            get_point_from_data(landmarks, "right_knee"),
        )

    return measurements


def get_point_from_data(landmarks, name):
    return (
        landmarks[name]["x"],
        landmarks[name]["y"],
    )


def create_barbell_tracker():
    """Create an OpenCV CSRT tracker."""
    if hasattr(cv2, "legacy") and hasattr(
        cv2.legacy, "TrackerCSRT_create"
    ):
        return cv2.legacy.TrackerCSRT_create()

    if hasattr(cv2, "TrackerCSRT_create"):
        return cv2.TrackerCSRT_create()

    raise RuntimeError(
        "CSRT tracker unavailable. Install opencv-contrib-python."
    )


def draw_barbell_tracking(frame, box, center, path):
    """Draw the barbell tracking box and movement path."""
    x, y, box_width, box_height = [
        int(value) for value in box
    ]

    cv2.rectangle(
        frame,
        (x, y),
        (x + box_width, y + box_height),
        (255, 180, 0),
        2,
    )

    cv2.circle(frame, center, 5, (0, 0, 255), -1)

    if len(path) >= 2:
        points = np.array(path, dtype=np.int32)

        cv2.polylines(
            frame,
            [points],
            False,
            (255, 0, 255),
            3,
        )

    cv2.putText(
        frame,
        "Barbell tracked",
        (20, 70),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (255, 180, 0),
        2,
    )

def draw_pose(frame, landmarks):
    height, width = frame.shape[:2]

    points = {}

    for name, data in landmarks.items():
        if not data["visible"]:
            continue

        x = data["pixel_x"]
        y = data["pixel_y"]

        if not (0 <= x < width and 0 <= y < height):
            continue

        points[LANDMARKS[name]] = (x, y)

        cv2.circle(
            frame,
            (x, y),
            5,
            (0, 220, 120),
            -1,
        )

    for start, end in CONNECTIONS:
        if start in points and end in points:
            cv2.line(
                frame,
                points[start],
                points[end],
                (0, 220, 120),
                2,
            )

    return frame


def process_video(input_path,
    output_path,
    max_frames=1800,
    barbell_roi=None):
    """
    Detect poses throughout a video and save an annotated copy.

    Returns per-frame landmarks and measurements.
    """

    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            f"Pose model not found: {MODEL_PATH}"
        )

    capture = cv2.VideoCapture(input_path)

    if not capture.isOpened():
        raise ValueError("Unable to open uploaded video.")

    fps = capture.get(cv2.CAP_PROP_FPS)
    fps = fps if fps and fps > 0 else 30.0

    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))

    output_path = output_path.rsplit(".", 1)[0] + ".avi"

    fourcc = cv2.VideoWriter_fourcc(*"MJPG")

    writer = cv2.VideoWriter(
        output_path,
        fourcc,
        fps,
        (width, height)
    )

    if not writer.isOpened():
        raise RuntimeError("Unable to create annotated AVI video.")

    if not writer.isOpened():
        capture.release()
        raise RuntimeError("Unable to create annotated video.")

    options = vision.PoseLandmarkerOptions(
        base_options=python.BaseOptions(
            model_asset_path=MODEL_PATH
        ),
        running_mode=vision.RunningMode.VIDEO,
        num_poses=1,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )

    frame_results = []
    processed_frames = 0
    detected_frames = 0

    barbell_tracker = None
    barbell_tracking_active = False
    barbell_tracking_status = "not_initialized"
    barbell_path = []

    try:
        with vision.PoseLandmarker.create_from_options(
            options
        ) as landmarker:

            while processed_frames < max_frames:
                success, frame = capture.read()

                if not success:
                    break

                
                # Initialize barbell tracker on the first frame.
                if processed_frames == 0 and barbell_roi is not None:
                    x, y, box_width, box_height = barbell_roi

                    if (
                        box_width <= 0
                        or box_height <= 0
                        or x < 0
                        or y < 0
                        or x + box_width > width
                        or y + box_height > height
                    ):
                        raise ValueError("Invalid barbell selection rectangle.")

                    barbell_tracker = create_barbell_tracker()

                    init_result = barbell_tracker.init(
                        frame,
                        (int(x), int(y), int(box_width), int(box_height)),
                    )

                    if init_result is not False:
                        barbell_tracking_active = True
                        barbell_tracking_status = "tracking"
                    else:
                        barbell_tracking_status = "initialization_failed"


                barbell_frame_data = {
                    "tracked": False,
                    "center": None,
                    "status": barbell_tracking_status,
                }

                # Update barbell position.
                if barbell_tracking_active:
                    tracking_success, tracked_box = barbell_tracker.update(frame)

                    if tracking_success:
                        bx, by, bw, bh = tracked_box

                        center = (
                            int(bx + bw / 2),
                            int(by + bh / 2),
                        )

                        barbell_path.append(center)

                        draw_barbell_tracking(
                            frame,
                            tracked_box,
                            center,
                            barbell_path,
                        )

                        barbell_frame_data = {
                            "tracked": True,
                            "center": {
                                "x": center[0],
                                "y": center[1],
                            },
                            "status": "tracking",
                        }

                    else:
                        barbell_tracking_active = False
                        barbell_tracking_status = "tracking_lost"
                        barbell_frame_data["status"] = "tracking_lost"


                # OpenCV uses BGR; MediaPipe expects SRGB.
                rgb_frame = cv2.cvtColor(
                    frame,
                    cv2.COLOR_BGR2RGB,
                )

                mp_image = mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=rgb_frame,
                )

                timestamp_ms = int(
                    processed_frames * 1000 / fps
                )

                detection = landmarker.detect_for_video(
                    mp_image,
                    timestamp_ms,
                )

                frame_data = {
                    "frame": processed_frames,
                    "timestamp_seconds": round(
                        processed_frames / fps, 3
                    ),
                    "pose_detected": False,
                    "landmarks": {},
                    "measurements": {},
                    "barbell": barbell_frame_data,
                }

                if detection.pose_landmarks:
                    pose = detection.pose_landmarks[0]

                    landmark_data = extract_landmarks(
                        pose, width, height
                    )

                    measurements = calculate_measurements(
                        landmark_data
                    )

                    draw_pose(frame, landmark_data)

                    frame_data.update({
                        "pose_detected": True,
                        "landmarks": landmark_data,
                        "measurements": measurements,
                    })

                    detected_frames += 1

                    cv2.putText(
                        frame,
                        f"Pose detected | Frame {processed_frames}",
                        (20, 35),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 220, 120),
                        2,
                    )
                else:
                    cv2.putText(
                        frame,
                        "Pose not detected",
                        (20, 35),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        0.7,
                        (0, 0, 255),
                        2,
                    )

                frame_results.append(frame_data)
                writer.write(frame)
                processed_frames += 1

    finally:
        capture.release()
        writer.release()

    if processed_frames == 0:
        raise ValueError("No video frames could be processed.")

    return {
        "total_frames_processed": processed_frames,
        "frames_with_pose": detected_frames,
        "pose_detection_rate": round(
            detected_frames / processed_frames, 3
        ),
        "fps": round(fps, 2),
        "resolution": {
            "width": width,
            "height": height,
        },
        "frames": frame_results,
        "barbell_tracking": {
            "status": barbell_tracking_status,
            "tracked_frames": len(barbell_path),
            "path": [
                {"x": point[0], "y": point[1]}
                for point in barbell_path
            ],
        },
    }
