import json
import math
from pathlib import Path


DEFAULT_SKILL_PATH = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "squat_assessment_skill.json"
)


def load_skill(skill_path=None):
    """Load the reusable assessment criteria."""
    path = Path(skill_path) if skill_path else DEFAULT_SKILL_PATH

    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def find_frame(frames, frame_number):
    """Find a processed frame using its original frame number."""
    for frame in frames:
        if frame.get("frame") == frame_number:
            return frame

    return None


def get_landmark(frame, name):
    """Return a landmark only when it is detected and visible."""
    if not frame:
        return None

    landmark = frame.get("landmarks", {}).get(name)

    if not landmark or not landmark.get("visible", False):
        return None

    return landmark


def estimate_torso_angle(frame):
    """
    Estimate torso inclination relative to the horizontal.

    This is a 2D image-plane estimate, not a clinical measurement.
    """
    shoulder = get_landmark(frame, "left_shoulder")
    hip = get_landmark(frame, "left_hip")

    if not shoulder or not hip:
        return None

    dx = hip["pixel_x"] - shoulder["pixel_x"]
    dy = hip["pixel_y"] - shoulder["pixel_y"]

    if abs(dx) < 1 and abs(dy) < 1:
        return None

    return round(
        math.degrees(math.atan2(abs(dy), abs(dx))),
        2
    )


def assess_depth(bottom_frame):
    """Report a hip/knee centre proxy without claiming exact depth."""
    hip = get_landmark(bottom_frame, "left_hip")
    knee = get_landmark(bottom_frame, "left_knee")

    measurement = None

    if hip and knee:
        measurement = {
            "hip_center_y": hip["pixel_y"],
            "knee_center_y": knee["pixel_y"],
            "vertical_difference_pixels": round(
                hip["pixel_y"] - knee["pixel_y"], 2
            ),
            "measurement_type": "2D landmark-centre proxy"
        }

    return {
        "status": "cannot_assess",
        "observed_measurement": measurement,
        "explanation": (
            "The hip and knee centres are detected, but the model does "
            "not identify the exact hip crease or top of the patella. "
            "The reference depth criterion therefore cannot be verified."
        ),
        "actionable_feedback": (
            "Record a clear side-view video in which the hip crease "
            "and top of the knee are visible to allow a more reliable "
            "depth assessment."
        ),
        "uncertainty": (
            "High: landmark centres are proxies for the anatomical "
            "reference points required by the document."
        )
    }


def assess_back_angle(bottom_frame):
    """Report an estimated torso angle without inventing a pass threshold."""
    angle = estimate_torso_angle(bottom_frame)

    measurement = None

    if angle is not None:
        measurement = {
            "torso_angle_degrees": angle,
            "reference_axis": "horizontal",
            "measurement_type": "2D image-plane estimate"
        }

    return {
        "status": "cannot_assess",
        "observed_measurement": measurement,
        "explanation": (
            "A torso inclination estimate can be calculated from "
            "the shoulder and hip landmarks. However, the reference "
            "does not define a numerical acceptable-angle range, "
            "so this measurement alone cannot establish compliance."
        ),
        "actionable_feedback": (
            "Keep the shoulder and hip visible throughout the movement. "
            "Review the torso position alongside the reference's "
            "qualitative guidance."
        ),
        "uncertainty": (
            "Moderate to high: the measurement is based on a 2D "
            "projection and does not establish spinal position."
        )
    }


def assess_hip_drive(frames, repetition):
    """Measure hip displacement from bottom to the end of ascent."""
    bottom_frame = find_frame(
        frames, repetition.get("bottom_frame")
    )
    end_frame = find_frame(
        frames, repetition.get("end_frame")
    )

    bottom_hip = get_landmark(bottom_frame, "left_hip")
    end_hip = get_landmark(end_frame, "left_hip")

    measurement = None

    if bottom_hip and end_hip:
        measurement = {
            "hip_vertical_displacement_pixels": round(
                bottom_hip["pixel_y"] - end_hip["pixel_y"], 2
            ),
            "measurement_type": "2D image-plane displacement",
            "positive_value_means": "Hip moved upward in the image"
        }

    return {
        "status": "cannot_assess",
        "observed_measurement": measurement,
        "explanation": (
            "Hip displacement can be measured between the bottom "
            "and end of the repetition. However, this alone does not "
            "establish whether hip drive followed the reference's "
            "recommended movement pattern."
        ),
        "actionable_feedback": (
            "Keep the hip and shoulder visible throughout the ascent "
            "for a more complete movement comparison."
        ),
        "uncertainty": (
            "High: hip displacement alone cannot establish the "
            "coordination of hip and torso movement."
        )
    }


def generic_unassessable(criterion):
    """Create an honest result for criteria unavailable to this setup."""
    limitations = criterion.get("limitations", [])

    return {
        "status": "cannot_assess",
        "observed_measurement": None,
        "explanation": (
            "The current side-view pose-analysis setup does not "
            "provide sufficient evidence to verify this criterion."
        ),
        "actionable_feedback": (
            limitations[0]
            if limitations
            else "Provide a clearer recording with the required view."
        ),
        "uncertainty": (
            "Insufficient visual evidence from the available recording."
        )
    }


def assess_squat_video(frames, repetitions, skill_path=None):
    """
    Assess each detected repetition against the reusable JSON skill.

    All results use the three assignment-required statuses.
    """
    skill = load_skill(skill_path)

    criteria = skill["criteria"]
    findings = []

    for rep_index, repetition in enumerate(repetitions, start=1):

        bottom_frame = find_frame(
            frames,
            repetition.get("bottom_frame")
        )

        for criterion in criteria:
            criterion_id = criterion["id"]

            if criterion_id == "depth":
                result = assess_depth(bottom_frame)

            elif criterion_id == "back_angle":
                result = assess_back_angle(bottom_frame)

            elif criterion_id == "hip_drive":
                result = assess_hip_drive(frames, repetition)

            else:
                result = generic_unassessable(criterion)

            findings.append({
                "criterion_id": criterion_id,
                "criterion_name": criterion["name"],
                "repetition": rep_index,
                "status": result["status"],
                "source_section": criterion.get("source_section"),
                "source_page": criterion.get("source_page"),
                "timestamp_seconds": repetition.get("bottom_time"),
                "frame_number": repetition.get("bottom_frame"),
                "observed_measurement": result["observed_measurement"],
                "explanation": result["explanation"],
                "actionable_feedback": result["actionable_feedback"],
                "uncertainty": result["uncertainty"]
            })

    status_counts = {
        "meets_standard": 0,
        "does_not_meet_standard": 0,
        "cannot_assess": 0
    }

    for finding in findings:
        status_counts[finding["status"]] += 1

    return {
        "skill_name": skill["skill_name"],
        "total_repetitions": len(repetitions),
        "assessment_summary": status_counts,
        "findings": findings,
        "disclaimer": (
            "Results are based on 2D video analysis and the available "
            "visual evidence. They are not a professional medical or "
            "biomechanical evaluation."
        )
    }
