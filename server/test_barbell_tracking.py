
import cv2

from services.pose_detector import process_video


INPUT_PATH = (
    "uploads/e39067fc-3303-4cf2-bbfb-e3ec5b904944.mp4"
)

OUTPUT_PATH = "outputs/barbell_test.avi"


# Read the first frame.
capture = cv2.VideoCapture(INPUT_PATH)

success, first_frame = capture.read()
capture.release()

if not success:
    raise RuntimeError("Could not read the uploaded video.")

print(
    "Video dimensions:",
    first_frame.shape[1],
    "x",
    first_frame.shape[0],
)

# Let the user select the barbell.
print("\nSelect the barbell using your mouse.")
print("Draw a rectangle around the barbell shaft.")
print("Press ENTER or SPACE to confirm.")
print("Press C to cancel.")

roi = cv2.selectROI(
    "Select Barbell",
    first_frame,
    fromCenter=False,
    showCrosshair=True,
)

cv2.destroyAllWindows()

if roi[2] == 0 or roi[3] == 0:
    raise RuntimeError("No barbell region selected.")

print("\nSelected ROI:", roi)

# Process video with pose and barbell tracking.
results = process_video(
    INPUT_PATH,
    OUTPUT_PATH,
    barbell_roi=roi,
)

print("\nTracking completed!")

print("\nBarbell tracking summary:")
print(results["barbell_tracking"])

print("\nAnnotated video:", OUTPUT_PATH)
