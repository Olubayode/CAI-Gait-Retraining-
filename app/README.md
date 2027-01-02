# 📱 CAI Gait — iPhone Web Demo

**Summary first:** open [`index.html`](index.html) over **HTTPS** in
Safari, then either allow the camera **or upload a prerecorded video**
(MP4/MOV/M4V/WebM) — no camera is needed for an upload. Choose the
model — **MediaPipe Pose** (live in the browser), **RTMPose
WholeBody** (offline on recorded video), or **RTMW3D** (offline
monocular 3D via rtmlib community ONNX, on recorded video) — and
camera position, watch overlay + graph + shoe-width meter,
and process/record a bout; stopping automatically prepares the
composite video, CSV, summary JSON and report for saving. Uploaded
videos stay on the device; the page does not send them to a server.

> ⚠️ **Research only.** The live browser model is MediaPipe Pose,
> which does not separate big toe from small toe. The frontal-plane
> value is an **unvalidated heel-to-foot-index proxy** for
> preview/timing — not a clinical inversion measurement. RTMPose
> WholeBody and RTMW3D run offline on recorded video and are also
> unvalidated against Vicon/Bertec; the RTMW3D exploratory 3D angle
> was very noisy at lab distance in Video 1 and Video 2. Do not use
> any of these outputs for diagnosis, treatment decisions, or
> unsupervised training.

---

## 🚀 Open it on your iPhone

### Option A — GitHub Pages (recommended)

**One-time setup by the repo owner:**

1. On GitHub, open the repository **Settings → Pages**.
2. Under **Build and deployment**, choose **Deploy from a branch**.
3. Select branch **`main`** and folder **`/ (root)`**.
4. Tap **Save** and wait for the deployment to finish.
5. On the iPhone, open in Safari:
   `https://olubayode.github.io/CAI-Gait-Retraining-/app/`
6. Optional: **Share → Add to Home Screen** for an app-like icon.

### Option B — any HTTPS host or localhost

- **Works:** any static HTTPS host serving this `app/` folder, or
  `http://localhost` during development.
- **Does not work for camera:** opening the raw HTML file from the
  Files/Downloads app, or a plain `http://` page — Safari requires a
  secure context for `getUserMedia` camera access.
- **No build step:** `index.html` is a single self-contained file.
  The pose model and WASM runtime load from CDN, so first use needs
  an internet connection.

---

## 🧠 Model selector — what actually runs where

| Selection | Runs live in iPhone browser? | What it means |
|---|---|---|
| **MediaPipe Pose** | ✅ Yes | 33 landmarks, heel + one foot-index, **no big/small-toe separation**. Preview/timing/framing only; frontal value is an unvalidated proxy. |
| **RTMPose WholeBody** | ❌ No — offline | 133 keypoints including heel, big toe, small toe. An offline measurement candidate (RTMW3D, below, is the other offline candidate). Record here, save the video, run RTMPose WholeBody on a computer with `--adapter rtmpose_wholebody`. Live overlay stays MediaPipe Pose preview and is labelled as such. |
| **RTMW3D** | 🖥️ Offline on recorded video | Approach B monocular 3D, wired offline via rtmlib community ONNX (~369 MB, CPU) and tested on Video 1 and Video 2: 100% detection in both, quality coverage 100% / 97% (left / right) in both, median shoe width 16.4 / 8.2 px (Video 1) and 15.2 / 7.6 px (Video 2), 2D initial-contact medians +3.71° / +34.06° (Video 1) and +0.23° / +30.30° (Video 2), exploratory 3D initial-contact medians −3.09° / +48.13° (Video 1) and −14.75° / +40.30° (Video 2). Not live in Safari; selecting it shows the offline export flow and the `--adapter rtmw3d` command. 3D angle very noisy at lab distance (SD 23.0–40.8°), unvalidated. |

**Why RTMPose WholeBody and RTMW3D are not faked as live:**
publicly hosted RTMW WholeBody ONNX files are roughly
**129 MB (m) to 229 MB (l)** before adding a person detector, the
RTMW3D community ONNX export used offline is about **369 MB**, and
iOS Safari has no WebGPU execution path in ONNX Runtime Web (WASM
CPU only). That combination is not a reliable live phone-browser
measurement today for either model. A future quantized/distilled
foot-focused model, native app, or server/offline route can revisit
this — with validation, not by relabelling MediaPipe Pose output.

**Offline export flow (RTMPose WholeBody and RTMW3D):**

1. Select **RTMPose WholeBody** or **RTMW3D** in the app. The
   selector status says plainly that the chosen model runs offline
   on recorded video and that the live overlay is MediaPipe Pose
   preview only.
2. Record a bout **or upload a prerecorded video** and process it;
   save the downloads on stop.
3. Copy the original/saved video to the computer with this repository.
4. Copy the offline command shown in the app (uploaded filename,
   position and leg assignment filled in), e.g. for RTMPose
   WholeBody:
   `python scripts/run_pose_test.py --video "YOUR_SAVED_VIDEO.mp4" --adapter rtmpose_wholebody --view rear --display`
   or, with **RTMW3D** selected, the same flow with
   `--adapter rtmw3d`:
   `python scripts/run_pose_test.py --video "YOUR_SAVED_VIDEO.mp4" --adapter rtmw3d --view rear --display`
5. Compare the RTMPose WholeBody or RTMW3D output against
   Vicon/Bertec on the same strides before trusting angles —
   RTMW3D's exploratory 3D angle in particular was very noisy at
   lab distance in Video 1 and Video 2.

---

## ⬆️ Upload a prerecorded video (skip the camera)

1. **Choose the model first** (selector at the top):
   - **MediaPipe Pose:** processes the uploaded video in the browser.
   - **RTMPose WholeBody:** live overlay is MediaPipe Pose preview
     only; RTMPose WholeBody runs offline afterwards
     (`--adapter rtmpose_wholebody`), and the export command uses
     the uploaded filename automatically. (RTMW3D is the other
     offline option, with `--adapter rtmw3d`.)
   - **RTMW3D:** wired offline via rtmlib community ONNX (not live
     in browser); selecting it shows the offline export flow, and
     the export command uses `--adapter rtmw3d` with the uploaded
     filename filled in automatically. Tested on Video 1 and
     Video 2 (100% detection, 100% / 97% left/right quality
     coverage, shoe width about 8–16 px, 3D angle very noisy).
2. **Choose camera setup/position** matching how the video was recorded
   (single = position only, both legs; multiple = right/left leg
   camera assignment). Side view still never reports inversion.
3. Tap **⬆️ Upload prerecorded video** and pick an **MP4, MOV, M4V or
   WebM** from Files/Photos (`video/*` picker).
4. The video plays in the preview with model overlay, live graph and
   shoe-width meter. Use **Play/Pause**, **Restart**, and the **scrub
   slider** to inspect it.
5. Tap **⏺️ Process full uploaded video & auto-save** to play from the
   start and save at the end — or scrub to a section and use
   **Start bout / Stop bout** below.
6. **Auto-saved outputs:** composite side-by-side video (🔵 original |
   🟣 model overlay, live graph below, where Safari supports canvas
   recording), landmarks/angles CSV, summary JSON (including uploaded
   filename/size/duration), and plain-language report.

---

## 🎥 How to record a bout with the camera

1. **Choose the model** in the selector at the top: **MediaPipe
   Pose** runs live in the browser; **RTMPose WholeBody** and
   **RTMW3D** are offline workflows — you record here with a
   MediaPipe Pose preview overlay, then process the saved video on
   a computer (`--adapter rtmpose_wholebody` or `--adapter rtmw3d`).
2. **Choose how many cameras:**
   - **Single camera (default):** choose only the position. It tracks
     **both legs**; no right/left assignment is asked.
   - **Multiple cameras:** assign which camera focuses on the
     **right** leg and which on the **left** leg, then say which
     camera this phone is. The assignment is saved in every output.
3. **Choose the camera position:**
   - **Rear / front:** the measurement positions.
   - **Rear-oblique:** usable with correction.
   - **Front-oblique:** needs care.
   - **Side:** **must never report inversion** — the app switches to
     gait timing + dorsiflexion/plantarflexion proxy instead.
4. **Tap “Start camera”** and allow access.
   - 🔵 **Original** label = camera view.
   - 🟣 **MediaPipe model** label = live pose overlay.
5. **Move closer** until each shoe is large in frame; verify offline big-toe-to-small-toe width reaches
   **≥100 px**, keeping both legs in frame.
   - Distance is the dominant error term.
   - Below 100 px the app flags caution/poor quality.
6. **Confirm protocol speed.** The default is **1.34 m/s (≈3.0 mph)**.
   Set the treadmill to that speed. If a participant cannot safely use
   it, change the speed in the app and use the same actual speed for
   baseline and cued; the speed is shown for every phase and saved in
   the summary/report.
7. **Run the protocol workflow** or record manually:
   - **Static calibration:** records 10 seconds standing still and can be stopped anytime.
   - **Familiarization:** adjustable timer, default 5:00, not analysed.
     Baseline can be started immediately before the countdown finishes;
     if the countdown completes, baseline starts automatically after a
     3-second transition.
   - **Baseline:** records 60 seconds, no cue, auto-stops/saves.
   - **Cued:** preset 60-second recording after the cue, auto-stops/saves.
   Manual Baseline/Cued bout recording remains available below.
8. **Tap “Stop bout & save automatically”** if stopping early.
   - The app prepares downloads immediately.
   - If Safari blocks multiple automatic downloads, tap each
     saved-file link shown on the page.

### What is saved after every bout

| File | Contents |
|---|---|
| `*_video.mp4` (or `.webm`) | Composite side-by-side recording: 🔵 original \| 🟣 model overlay + live graph, where supported |
| `*_landmarks-angles.csv` | Per-frame, per-leg landmarks, angle proxy, shoe-width proxy, visibility, quality, camera setup |
| `*_summary.json` | Bout metadata, camera/leg assignment, per-leg statistics, timing-event estimates |
| `*_report.txt` | Plain-language summary with the research-only caveats |

---

## 🔬 What is — and is not — measured

**What the live demo does:**

- **Detection/tracking (live):** MediaPipe Pose Landmarker in the browser — the only live model. RTMPose WholeBody and RTMW3D run offline on recorded video (see model selector above).
- **Graph:** frontal-plane **proxy** from heel → foot-index relative
  to the shank (inversion-positive sign convention), or a
  dorsiflexion proxy in side mode.
- **Timing:** heel-height minima as initial-contact estimates.
- **Quality:** landmark visibility + heel-to-foot-index shoe-width proxy in pixels (not the offline big-toe-to-small-toe width), with the
  ≥100 px target shown live.
- **Privacy:** processing is on-device; files exist only when you
  save the downloads.

**What it does not do:**

- **No big/small-toe separation** in MediaPipe, so the frontal value
  cannot be treated as the lab inversion construct.
- **No Vicon/Bertec validation yet** — angle accuracy on the same
  strides is still the paired lab validation milestone.
- **No clinical claims:** not for diagnosis, treatment, autonomous
  cue selection, home use, or running.
- **Side view never reports inversion**, by design and by gate.

**Measurement-grade route:** save the bout video, run it through the
offline RTMPose WholeBody pipeline (`--adapter rtmpose_wholebody`)
or the offline RTMW3D pipeline (`--adapter rtmw3d`, wired via
rtmlib community ONNX) in this repository, and compare against
Vicon/Bertec/MotionMonitor on the same strides. Neither offline
model is validated yet, and RTMW3D's exploratory 3D angle was very
noisy at lab distance in Video 1 and Video 2 and on the synthetic closer-view mannequin (100% detection, 2D MAE 23.6°/43.5°, 3D MAE 80.4°/72.2°), so a real closer view
(shoe ≥100 px) comes first.

### Pending-validation panel in the app

The app includes a **Validation status** panel marked
**Pending validation**. Agreement statistics — **ICC, bias, MAE,
Bland–Altman limits, MDC95, and coverage** — activate only after
paired validation against **Vicon / Bertec / MotionMonitor** on the
same strides. The app does **not** calculate a live ICC.

The panel also shows the published **Foot4D vs. Vicon** comparator
(*Sensors*, July 2026; 60 ankle-injury patients; ankle frontal-plane
**ICC ≈ 0.807**) as a benchmark only. That number is **not our
result**: it was not calculated from Video 1, Video 2, synthetic
data, or this app, and it does not validate the phone system. When
paired data exist, our ICC will be reported together with bias, MAE,
Bland–Altman limits, and MDC95 — never ICC alone.

---

## 🛠️ Troubleshooting

- **Camera button does nothing / permission denied:**
  - Confirm the page is HTTPS (GitHub Pages) in Safari.
  - Check **Settings → Safari → Camera** on the iPhone.
  - Reload and allow access when prompted.
- **Model fails to load:**
  - The page says so explicitly; camera recording and Demo mode
    still work.
  - Check the internet connection (CDN model/WASM) and reload.
- **Only one download saved automatically:**
  - Safari may block multiple automatic downloads.
  - Tap each saved-file link listed after stopping the bout.
- **Uploaded MOV will not play:**
  - Safari support depends on the codec inside the file. iPhone-recorded
    MOV/MP4 usually works; if not, export/convert to H.264 MP4 and retry.
  - The original file can still be processed offline with RTMPose
    WholeBody (`--adapter rtmpose_wholebody`) or RTMW3D
    (`--adapter rtmw3d`).
- **Video file missing but CSV/report saved:**
  - Some Safari versions limit `MediaRecorder`/canvas capture.
  - The data files still save; screen-record as a fallback if needed.
- **Angles look wild:**
  - Check framing first and move closer; verify ≥100 px using the offline big-toe-to-small-toe width, not MediaPipe heel-to-foot-index scale alone.
  - Confirm the selected position matches where the phone actually is.
  - Remember: MediaPipe Pose frontal output is a proxy, not a
    measurement; RTMPose WholeBody and RTMW3D offline angles are
    also unvalidated, and the RTMW3D 3D angle was very noisy at
    lab distance (SD 23.0–40.8° in Video 1 and Video 2).

## 🧪 Demo mode

- **Tap “Try demo mode”** for a synthetic walker with live overlay,
  graph, recording and downloads — no camera or model required.
- **Purpose:** preview the interface and file outputs anywhere.
- **Not evidence:** synthetic demo motion is illustrative only.

## Local backend mode (run RTMPose/RTMW3D from the app)

GitHub Pages cannot run Python models. On your computer, start:

```cmd
python scripts\local_app_server.py
```

Open <http://localhost:8000/app/>. The app detects `/api/health`, changes the Process button for RTMPose WholeBody/RTMW3D, uploads the selected video to the local Python server, runs the model locally, and displays stats plus output links/video in the app.
