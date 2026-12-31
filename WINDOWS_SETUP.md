# CAI Gait Project — Windows local setup (HP Omen)

Recommended location:

```text
Documents\TSU\CAI Gait Project
```

The Python virtual environment will be created inside that folder as `.venv`.

## 1. Install prerequisites

If Anaconda is already installed, use the Anaconda route below; you do not need a separate python.org install.

Optional:

- Git for Windows, for pulling updates from GitHub.
- Visual Studio Code, recommended for editing.

## 2. Put the project in Documents\TSU

Extract the supplied ZIP so the project files are directly inside:

```text
Documents\TSU\CAI Gait Project\README.md
Documents\TSU\CAI Gait Project\app\index.html
Documents\TSU\CAI Gait Project\src\...
Documents\TSU\CAI Gait Project\scripts\...
```

Avoid a double-nested folder such as `CAI Gait Project\CAI Gait Project\README.md`.

## 3. Create the environment and install dependencies

Open PowerShell in the project folder. In File Explorer, open the folder, right-click empty space, and choose **Open in Terminal** if available.

If PowerShell blocks scripts for this session, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Then run the Anaconda setup:

```powershell
.\setup_anaconda_windows.ps1
```

This creates/updates the conda environment `cai-gait` from `environment.yml`, installs the project with RTMPose/RTMW3D and MediaPipe extras, installs matplotlib for reports, and runs the test suite.

Alternative without Anaconda:

```powershell
.\setup_windows.ps1
```

That creates a local `.venv` instead.

First model run may download model files and therefore needs internet. Later runs can work offline once models are cached.

## 4. Activate the environment in future sessions

Anaconda:

```powershell
conda activate cai-gait
```

Your prompt should show `(cai-gait)`.

Alternative `.venv` route:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 5. Run the phone/web app locally on the computer

```powershell
.\run_app_windows.ps1
```

Then open:

```text
http://localhost:8000/app/
```

Camera access works on localhost in modern browsers. For the iPhone, the GitHub Pages HTTPS version remains easier.

## 6. Run RTMPose WholeBody on a recorded video

Put a test video in the project folder or use a full path:

```powershell
.\run_pose_windows.ps1 -Video "C:\Users\<you>\Videos\closer-test.mp4" -Adapter rtmpose_wholebody -View rear -Label closer_rtmpose
```

RTMW3D:

```powershell
.\run_pose_windows.ps1 -Video "C:\Users\<you>\Videos\closer-test.mp4" -Adapter rtmw3d -View rear -Label closer_rtmw3d
```

MediaPipe baseline:

```powershell
.\run_pose_windows.ps1 -Video "C:\Users\<you>\Videos\closer-test.mp4" -Adapter mediapipe_pose -View rear -Label closer_mediapipe
```

Outputs are written under `outputs\<label>\`.

## 7. Run tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## 8. Update from GitHub later

If the folder is a Git clone:

```powershell
git pull
.\setup_windows.ps1
```

Do not put actual MotionMonitor participant data in the public GitHub repository.

## Run selected model from the app locally

Use the local backend server instead of `python -m http.server`:

```cmd
conda activate cai-gait
cd "OneDrive\Documents\TSU\CAI_Gait_Project"
python scripts\local_app_server.py
```

Then open <http://localhost:8000/app/>, upload a video, select **RTMPose WholeBody** or **RTMW3D**, and click **Run ... locally on this computer & show result**. Python runs the selected model locally and returns stats, overlay/side-by-side video, CSVs and JSON links inside the app. Outputs are saved under `outputs\app_runs\`.


If side-by-side video is missing with `WinError 2`, install ffmpeg into the environment:

```cmd
conda activate cai-gait
conda install -c conda-forge ffmpeg
```
