
from statistics import median


def smooth_angles(values, window_size=5):
    """Apply a rolling median to reduce landmark jitter."""
    smoothed = []

    for i in range(len(values)):
        start = max(0, i - window_size // 2)
        end = min(len(values), i + window_size // 2 + 1)

        available = [v for v in values[start:end] if v is not None]

        smoothed.append(median(available) if available else None)

    return smoothed


def analyze_squat_reps(frames):
    """
    Detect squat repetitions using knee-angle movement.

    A repetition begins when the knee angle drops from the
    estimated standing baseline and completes when the person
    returns to a near-standing position.
    """

    valid_angles = []

    for frame in frames:
        measurements = frame.get("measurements", {})
        angle = measurements.get("left_knee_angle")

        valid_angles.append(angle)

    smoothed = smooth_angles(valid_angles)

    # Estimate standing baseline using relatively extended frames.
    standing_angles = [
        angle for angle in smoothed
        if angle is not None and angle >= 145
    ]

    if not standing_angles:
        return {
            "total_reps": 0,
            "standing_baseline": None,
            "repetitions": [],
            "message": "Unable to establish a standing baseline."
        }

    baseline = median(standing_angles)

    # Detection thresholds are algorithmic heuristics, not
    # squat standards from the reference document.
    descent_threshold = baseline - 25
    return_threshold = baseline - 20
    minimum_angle_drop = 35

    repetitions = []
    active_rep = None
    return_frame_count = 0

    for index, angle in enumerate(smoothed):

        if angle is None:
            continue

        frame = frames[index]
        timestamp = frame["timestamp_seconds"]

        if active_rep is None:

            if angle < descent_threshold:
                active_rep = {
                    "start_frame": frame["frame"],
                    "start_time": timestamp,
                    "bottom_frame": frame["frame"],
                    "bottom_time": timestamp,
                    "minimum_knee_angle": angle,
                }

        else:

            # Track the deepest point of this repetition.
            if angle < active_rep["minimum_knee_angle"]:
                active_rep["minimum_knee_angle"] = angle
                active_rep["bottom_frame"] = frame["frame"]
                active_rep["bottom_time"] = timestamp

            if angle >= return_threshold:
                return_frame_count += 1
            else:
                return_frame_count = 0

            # Require several consecutive near-standing frames.
            if return_frame_count >= 3:

                end_index = index
                duration = (
                    timestamp - active_rep["start_time"]
                )

                angle_drop = (
                    baseline - active_rep["minimum_knee_angle"]
                )

                if duration >= 0.6 and angle_drop >= minimum_angle_drop:
                    active_rep.update({
                        "end_frame": frames[end_index]["frame"],
                        "end_time": timestamp,
                        "duration_seconds": round(duration, 2),
                        "minimum_knee_angle": round(
                            active_rep["minimum_knee_angle"], 2
                        ),
                    })

                    repetitions.append(active_rep)

                active_rep = None
                return_frame_count = 0

    return {
        "total_reps": len(repetitions),
        "standing_baseline": round(baseline, 2),
        "repetitions": repetitions,
        "message": (
            "Repetitions detected."
            if repetitions
            else "No complete repetitions detected."
        )
    }
