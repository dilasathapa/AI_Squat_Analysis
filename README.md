# SquatIQ – AI-Powered Squat Analysis

SquatIQ is a video-based squat analysis application that uses computer vision to detect body landmarks, identify squat repetitions, track barbell movement, and provide structured feedback based on a reference squat assessment guide.

The application accepts uploaded squat videos and generates an annotated video alongside an assessment report. It is designed to demonstrate practical computer vision, movement analysis, and evidence-based feedback rather than claim production-grade fitness coaching accuracy.

## Features

- **Video Upload:** Upload MP4 or MOV squat videos through a drag-and-drop interface.
- **Pose Detection:** Detect body landmarks using MediaPipe Pose Landmarker.
- **Movement Analysis:** Calculate joint angles and track changes in body position.
- **Repetition Detection:** Identify squat repetitions and estimate their bottom positions using knee-angle changes.
- **Barbell Tracking:** Select the barbell region manually in the first video frame and track its movement using OpenCV CSRT.
- **Annotated Video:** Generate a playable MP4 showing detected body landmarks, skeleton connections, and barbell movement.
- **Reference-Based Assessment:** Evaluate squat-related criteria using a structured JSON assessment skill.
- **Evidence-Based Feedback:** Include timestamps, observations, explanations, actionable feedback, and uncertainty.
- **Uncertainty Handling:** Return `cannot_assess` when the available video evidence is insufficient to make a reliable assessment.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Pose estimation | MediaPipe Pose Landmarker |
| Video processing | OpenCV |
| Barbell tracking | OpenCV CSRT Tracker |
| Video encoding | FFmpeg through imageio-ffmpeg |
| Numerical processing | NumPy |
| Assessment rules | Python and JSON |

## Architecture

SquatIQ uses a separate frontend and backend.

```text
                 User
                   |
                   v
          React + Vite Frontend
                   |
             Video Upload
          + Barbell Region Selection
                   |
                   v
             FastAPI Backend
                   |
          +--------+--------+
          |                 |
          v                 v
     MediaPipe Pose     OpenCV CSRT
       Detection         Tracking
          |                 |
          v                 v
    Body Landmarks      Barbell Path
          |                 |
          +--------+--------+
                   |
                   v
          Squat Repetition
             Analysis
                   |
                   v
        Reference-Based Assessment
                   |
                   v
          OpenCV Annotation
                   |
                   v
             FFmpeg MP4
              Conversion
                   |
                   v
          Structured API Result
                   |
                   v
           React Results UI
```

### Processing workflow

1. The user uploads a squat video.
2. The frontend displays the first frame for manual barbell region selection.
3. The video and selected region coordinates are sent to the FastAPI backend.
4. MediaPipe processes the video and extracts body landmarks.
5. Joint angles and movement information are calculated.
6. The repetition analyzer identifies squat repetitions and bottom positions.
7. OpenCV CSRT tracks the manually selected barbell region across frames.
8. The assessment engine evaluates available evidence against the JSON skill.
9. OpenCV generates an annotated intermediate video.
10. FFmpeg converts the intermediate AVI into a browser-compatible MP4.
11. The frontend displays the annotated video and structured assessment results.

## Project Structure

```text
AI_Squat_Analysis/
│
├── client/
│   ├── public/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   ├── index.css
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
│
├── server/
│   ├── models/
│   │   └── pose_landmarker_lite.task
│   │
│   ├── services/
│   │   ├── pose_detector.py
│   │   ├── squat_analyzer.py
│   │   └── squat_assessment.py
│   │
│   ├── skills/
│   │   └── squat_assessment_skill.json
│   │
│   ├── uploads/
│   ├── outputs/
│   ├── main.py
│   ├── requirements.txt
│   └── test_barbell_tracking.py
│
└── README.md
```

## Prerequisites

Install the following before running the application:

- Python 3.11
- Node.js and npm
- pip
- FFmpeg executable supplied through `imageio-ffmpeg`

The MediaPipe model file is included in `server/models/`.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/dilasathapa/AI_Squat_Analysis.git
cd AI_Squat_Analysis
```

### 2. Set up the backend

Navigate to the server directory:

```bash
cd server
```

Create a Python virtual environment:

```bash
python3.11 -m venv venv
```

Activate it:

**macOS/Linux**

```bash
source venv/bin/activate
```

**Windows**

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Start the backend

From the `server` directory:

```bash
uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

The backend will be available at:

```text
http://127.0.0.1:8000
```

API health check:

```text
http://127.0.0.1:8000/api/v1/health
```

FastAPI interactive documentation:

```text
http://127.0.0.1:8000/docs
```

### 4. Set up the frontend

Open another terminal and navigate to the client directory:

```bash
cd client
```

Install dependencies:

```bash
npm install
```

Start the development server:

```bash
npm run dev
```

Open the application:

```text
http://localhost:5173
```

## How to Use SquatIQ

1. Open the application in your browser.
2. Upload a side-view squat video.
3. Wait for the video preview to load.
4. Draw a rectangle around the barbell shaft in the first frame.
5. Click **Analyse my squat and track barbell**.
6. Wait for video processing and assessment.
7. Review the repetition count and pose detection information.
8. Watch the annotated video.
9. Review the assessment findings, measurements, timestamps, and feedback.

**Recommended recording conditions:**

- Record from a side-view angle.
- Keep the full body visible.
- Ensure sufficient lighting.
- Avoid significant motion blur.
- Keep the barbell visible throughout the recording.

## Squat Assessment Methodology

The assessment criteria are maintained separately from the application logic in:

`server/skills/squat_assessment_skill.json`

This makes the assessment rules inspectable and reusable without embedding all reference information directly into the video-processing code.

The skill includes the following criteria:

| Criterion | Assessment consideration |
|---|---|
| Squat depth | Hip position relative to the top of the patella |
| Knee position | Knee alignment and outward tracking |
| Stance | Foot spacing and toe angle |
| Eye gaze | Direction of gaze |
| Back angle | Torso inclination and back position |
| Hip drive | Hip movement during the ascent |
| Bar placement | Position of the bar relative to the upper back |
| Rack height | Initial bar position relative to the body |

Each criterion supports three possible outcomes:

- `meets_standard`
- `does_not_meet_standard`
- `cannot_assess`

The assessment engine uses `cannot_assess` when the recording does not provide enough evidence to make a reliable judgement.

### Measurement and evidence

The assessment output is designed to include:

- Criterion name and repetition number.
- Assessment status.
- Reference section.
- Relevant timestamp and frame number.
- Available observed or estimated measurements.
- Explanation of the finding.
- Actionable feedback.
- Uncertainty information.

No universal numeric thresholds are invented where the reference document does not establish them.

## Repetition Detection

The repetition analyzer uses knee-angle measurements extracted from pose landmarks.

Its processing includes:

1. Estimating a standing baseline knee angle.
2. Applying median smoothing to reduce frame-to-frame fluctuations.
3. Detecting descent based on changes from the standing baseline.
4. Identifying the bottom position using the minimum knee angle.
5. Detecting the return to standing.
6. Recording repetition start, bottom, end, and duration.

The current approach is heuristic and may require adjustment for different body proportions, camera positions, and squat styles.

## Barbell Tracking

Barbell tracking is implemented separately from pose detection.

The user manually selects a rectangular region around the barbell in the first frame. OpenCV's CSRT tracker then attempts to follow that region across subsequent frames.

The system records:

- Tracked barbell coordinates.
- Number of successfully tracked frames.
- Barbell movement path.
- Tracking status.

**Important:** This is visual region tracking, not independent AI-based barbell detection. Tracking can fail if the barbell becomes occluded, moves significantly, or leaves the selected region.

## Testing

The application has been tested locally using squat video recordings.

| Test | Expected behaviour | Result |
|---|---|---|
| Side-view squat video | Detect pose, repetitions, and track barbell | Passed |
| Annotated video generation | Generate playable MP4 | Passed |
| Manual barbell selection | Initialize CSRT tracking | Passed |
| Front-facing squat video | Process available visual evidence without assuming side-view criteria are assessable | Processing and conversion tested; further validation needed |
| Low-quality or partially occluded video | Avoid unsupported assessment claims | Further testing needed |

### Testing observations

- A side-view recording successfully demonstrated pose detection, repetition identification, barbell tracking, and annotated video playback.
- A front-facing recording exposed a disk-space issue during MP4 conversion. The generated AVI was successfully converted after freeing storage.
- The backend was subsequently updated to delete the intermediate AVI after successful conversion.
- OpenCV was standardized to `opencv-contrib-python` to avoid conflicts between duplicate OpenCV installations.

## Limitations and Future Improvements

### Current limitations

1. **Camera angle:** The system is primarily designed for side-view recordings.
2. **2D pose estimation:** Body landmarks are estimated in image coordinates, not full 3D space.
3. **Depth assessment:** Exact hip crease and patella landmarks are not directly identified, so precise squat depth assessment remains limited.
4. **Knee tracking:** Side-view recordings cannot reliably establish medial or lateral knee alignment.
5. **Eye gaze:** Head or face direction does not establish actual eye gaze.
6. **Back angle:** Torso inclination can be estimated, but the reference does not establish a universal acceptable numerical range.
7. **Barbell placement:** The system does not independently identify the spine of the scapula.
8. **Barbell tracking:** Requires manual initial selection and may lose the object during occlusion.
9. **Repetition detection:** Heuristic angle thresholds may not generalize to every recording.
10. **Performance:** High-resolution videos can require substantial processing time and disk space.

### Potential improvements

- Automatic barbell detection.
- Improved tracking recovery after occlusion.
- More robust repetition detection across different squat styles.
- Better confidence calibration and visibility checks.
- Multi-view or 3D pose estimation.
- More comprehensive difficult-video validation.
- Asynchronous processing with progress updates.
- Persistent assessment history and downloadable reports.

## AI Usage and Development Approach

AI-assisted development was used to support implementation, debugging, and technical problem-solving.

The development approach included:

- Using AI assistance to plan the application architecture and break the assignment into manageable components.
- Reviewing and adapting generated implementation suggestions rather than treating them as automatically correct.
- Validating MediaPipe model loading and pose detection locally.
- Testing OpenCV CSRT tracking with a manually selected barbell region.
- Investigating dependency conflicts and standardizing the OpenCV installation.
- Debugging FFmpeg conversion failures and identifying disk-space exhaustion as the actual cause.
- Verifying the generated annotated video through manual playback.

Core implementation decisions, local execution, and testing were checked against the actual application behaviour.

### Development time

Actual development time: **6 hours**

## Disclaimer

SquatIQ is an experimental computer-vision project intended for educational and technical demonstration.

Its feedback should not be treated as medical advice, a substitute for a qualified fitness professional, or a definitive judgement of exercise safety.

The reliability of its observations depends on recording quality, camera angle, visibility, and tracking performance.

---

**Built as a computer vision and full-stack engineering assignment.**