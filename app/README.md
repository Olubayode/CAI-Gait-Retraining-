# 📱 CAI Gait — iPhone Web Demo

**Summary first:** open [`index.html`](index.html) over **HTTPS** in
Safari, then either allow the camera **or upload a prerecorded video**
(MP4/MOV/M4V/WebM) — no camera is needed for an upload. Choose the
model and camera position, watch overlay + graph + shoe-width meter,
and process/record a bout; stopping automatically prepares the
composite video, CSV, summary JSON and report for saving. Uploaded
videos stay on the device; the page does not send them to a server.

> ⚠️ **Research only.** The live browser model is MediaPipe, which does
> not separate big toe from small toe. The frontal-plane value is an
> **unvalidated heel-to-foot-index proxy** for preview/timing — not a
> clinical inversion measurement. Do not use it for diagnosis,
> treatment decisions, or unsupervised training.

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
| **RTMPose WholeBody** | ❌ No — offline | 133 keypoints including heel, big toe, small toe. The measurement model. Record here, save the video, run RTMPose on a computer. Live overlay stays MediaPipe preview and is labelled as such. |
| **RTMW3D** | 🖥️ Offline on recorded video | Approach B monocular 3D, wired via rtmlib ONNX (~369 MB, CPU) and run on Video 1 + Video 2. Not live in Safari; selecting it shows the offline export flow. 3D angle very noisy at lab distance, unvalidated. |

**Why RTMPose is not faked as live:** publicly hosted RTMW WholeBody
ONNX files are roughly **129 MB (m) to 229 MB (l)** before adding a
person detector, and iOS Safari has no WebGPU execution path in
ONNX Runtime Web (WASM CPU only). That combination is not a reliable
live phone-browser measurement today. A future quantized/distilled
foot-focused model, native app, or server/offline route can revisit
this — with validation, not by relabelling MediaPipe output.

**RTMPose export flow:**

1. Select **RTMPose WholeBody** in the app.
2. Record a bout **or upload a prerecorded video** and process it;
   save the downloads on stop.
3. Copy the original/saved video to the computer with this repository.
4. Copy the offline command shown in the app (uploaded filename,
   position and leg assignment filled in), e.g.
   `python scripts/run_pose_test.py --video "YOUR_SAVED_VIDEO.mp4" --adapter rtmpose_wholebody --view rear --display`
5. Compare against Vicon/Bertec on the same strides.

---

## ⬆️ Upload a prerecorded video (skip the camera)

1. **Choose the model first** (selector at the top):
   - **MediaPipe Pose:** processes the uploaded video in the browser.
   - **RTMPose WholeBody:** live overlay is MediaPipe preview only;
     RTMPose runs offline afterwards, and the export command uses the
     uploaded filename automatically.
   - **RTMW3D:** wired offline (not live in browser); selecting it shows the offline export flow.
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

1. **Choose how many cameras:**
   - **Single camera (default):** choose only the position. It tracks
     **both legs**; no right/left assignment is asked.
   - **Multiple cameras:** assign which camera focuses on the
     **right** leg and which on the **left** leg, then say which
     camera this phone is. The assignment is saved in every output.
2. **Choose the camera position:**
   - **Rear / front:** the measurement positions.
   - **Rear-oblique:** usable with correction.
   - **Front-oblique:** needs care.
   - **Side:** **must never report inversion** — the app switches to
     gait timing + dorsiflexion/plantarflexion proxy instead.
3. **Tap “Start camera”** and allow access.
   - 🔵 **Original** label = camera view.
   - 🟣 **MediaPipe model** label = live pose overlay.
4. **Move closer** until the shoe-width indicator reaches
   **≥100 px**, keeping both legs in frame.
   - Distance is the dominant error term.
   - Below 100 px the app flags caution/poor quality.
5. **Choose Baseline or Cued**, add an optional session code
   (a code, not a name), then tap **Start bout**.
6. **Tap “Stop bout & save automatically.”**
   - The app prepares downloads immediately.
   - If Safari blocks multiple automatic downloads, tap each
     saved-file link shown on the page.

### What is saved after every bout

| File | Contents |
|---|---|
| `*_video.mp4` (or `.webm`) | Composite side-by-side recording: 🔵 original \| 🟣 model overlay + live graph, where supported |
| `*_landmarks-angles.csv` | Per-frame, per-leg landmarks, angle proxy, shoe width, visibility, quality, camera setup |
| `*_summary.json` | Bout metadata, camera/leg assignment, per-leg statistics, timing-event estimates |
| `*_report.txt` | Plain-language summary with the research-only caveats |

---

## 🔬 What is — and is not — measured

**What the live demo does:**

- **Detection/tracking (live):** MediaPipe Pose Landmarker in the browser — the only live model. RTMPose and RTMW3D run offline on recorded video (see model selector above).
- **Graph:** frontal-plane **proxy** from heel → foot-index relative
  to the shank (inversion-positive sign convention), or a
  dorsiflexion proxy in side mode.
- **Timing:** heel-height minima as initial-contact estimates.
- **Quality:** landmark visibility + shoe width in pixels, with the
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
offline RTMPose WholeBody pipeline in this repository, and compare
against Vicon/Bertec/MotionMonitor on the same strides.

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
  - The original file can still be processed offline with RTMPose.
- **Video file missing but CSV/report saved:**
  - Some Safari versions limit `MediaRecorder`/canvas capture.
  - The data files still save; screen-record as a fallback if needed.
- **Angles look wild:**
  - Check the shoe-width indicator first — move closer (≥100 px).
  - Confirm the selected position matches where the phone actually is.
  - Remember: MediaPipe frontal output is a proxy, not a measurement.

## 🧪 Demo mode

- **Tap “Try demo mode”** for a synthetic walker with live overlay,
  graph, recording and downloads — no camera or model required.
- **Purpose:** preview the interface and file outputs anywhere.
- **Not evidence:** synthetic demo motion is illustrative only.
