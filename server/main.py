
import json
import uuid
import subprocess
import imageio_ffmpeg
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from services.pose_detector import process_video
from services.squat_analyzer import analyze_squat_reps
from services.squat_assessment import assess_squat_video


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app = FastAPI(title="SquatIQ API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "https://ai-squat-analysis.vercel.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")


@app.get("/")
def root():
    return {"message": "Welcome to SquatIQ API"}


@app.get("/api/v1/health")
def health():
    return {"success": True, "message": "SquatIQ API is running"}


@app.post("/api/v1/analyze")
async def analyze_video(
    file: UploadFile = File(...),
    barbell_x: int | None = Form(None),
    barbell_y: int | None = Form(None),
    barbell_width: int | None = Form(None),
    barbell_height: int | None = Form(None),
):
    allowed_extensions = {".mp4", ".mov"}

    extension = Path(file.filename or "").suffix.lower()

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail="Only MP4 and MOV videos are supported."
        )

    roi_values = [
        barbell_x,
        barbell_y,
        barbell_width,
        barbell_height,
    ]

    # Either all four ROI values must be supplied or none.
    if any(value is not None for value in roi_values):
        if any(value is None for value in roi_values):
            raise HTTPException(
                status_code=400,
                detail="All four barbell selection coordinates are required."
            )

        if barbell_width <= 0 or barbell_height <= 0:
            raise HTTPException(
                status_code=400,
                detail="Barbell selection dimensions must be positive."
            )

        barbell_roi = (
            barbell_x,
            barbell_y,
            barbell_width,
            barbell_height,
        )
    else:
        barbell_roi = None

    video_id = str(uuid.uuid4())
    input_path = UPLOAD_DIR / f"{video_id}{extension}"
    annotated_path = OUTPUT_DIR / f"{video_id}_annotated.avi"
    assessment_path = OUTPUT_DIR / f"{video_id}_assessment.json"

    try:
        contents = await file.read()

        if not contents:
            raise HTTPException(
                status_code=400,
                detail="Uploaded video is empty."
            )

        input_path.write_bytes(contents)

        pose_result = process_video(
            str(input_path),
            str(annotated_path),
            barbell_roi=barbell_roi,
        )

        # Convert annotated AVI to browser-compatible MP4.
        playable_path = OUTPUT_DIR / f"{video_id}_annotated.mp4"

        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-i", str(annotated_path),
                "-c:v", "libx264",
                "-preset", "fast",
                "-crf", "23",
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
                str(playable_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        # Remove the large intermediate AVI after successful MP4 conversion
        if annotated_path.exists():
            annotated_path.unlink()

        repetitions = analyze_squat_reps(pose_result["frames"])

        assessment = assess_squat_video(
            pose_result["frames"],
            repetitions["repetitions"]
        )

        response = {
            "success": True,
            "video_id": video_id,
            "video_info": {
                "fps": pose_result["fps"],
                "resolution": pose_result["resolution"],
                "total_frames_processed": pose_result["total_frames_processed"],
                "frames_with_pose": pose_result["frames_with_pose"],
                "pose_detection_rate": pose_result["pose_detection_rate"],
            },
            "repetition_analysis": repetitions,
            "assessment": assessment,
            "barbell_tracking": pose_result.get("barbell_tracking"),
            "annotated_video_url": f"/outputs/{video_id}_annotated.mp4",
        }

        assessment_path.write_text(
            json.dumps(response, indent=2),
            encoding="utf-8"
        )

        return response

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Video analysis failed: {str(error)}"
        )

    finally:
        await file.close()
