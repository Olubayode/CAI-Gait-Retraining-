$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
Write-Host "Starting CAI gait local app server..."
Write-Host "Open http://localhost:8000/app/ in your browser."
Write-Host "Upload a video, select RTMPose WholeBody or RTMW3D, then Process."
python scripts\local_app_server.py --host 127.0.0.1 --port 8000
