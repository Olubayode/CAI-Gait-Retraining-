#!/usr/bin/env python3
"""Local CAI gait app server.

Serves the web app and runs RTMPose WholeBody / RTMW3D locally on uploaded
videos, returning stats and output links to the app. Research only.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import re
import subprocess
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
UPLOADS = ROOT / "outputs" / "app_uploads"
OUTPUTS = ROOT / "outputs" / "app_runs"
ADAPTERS = {"rtmpose": "rtmpose_wholebody", "rtmw3d": "rtmw3d"}
VIEWS = {"rear", "front", "rear-oblique-left", "rear-oblique-right",
         "front-oblique-left", "front-oblique-right", "side-left", "side-right"}


def safe_name(name: str) -> str:
    name = Path(unquote(name or "video.mp4")).name
    return re.sub(r"[^A-Za-z0-9._ -]+", "_", name) or "video.mp4"


def video_crop(path: Path) -> str | None:
    try:
        import cv2
        cap = cv2.VideoCapture(str(path))
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cap.release()
        if w > 0 and h > 0:
            return f"0,0,{w},{h}"
    except Exception:
        pass
    return None


class Handler(BaseHTTPRequestHandler):
    server_version = "CAIGaitLocal/1.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[local-app] " + (fmt % args) + "\n")

    def send_json(self, payload, status=200):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/health":
            return self.send_json({"ok": True, "local_backend": True,
                                   "models": ["rtmpose", "rtmw3d"]})
        if parsed.path == "/api/latest":
            runs = sorted([d for d in OUTPUTS.glob("*") if (d / "stats.json").exists()],
                          key=lambda d: d.stat().st_mtime, reverse=True) if OUTPUTS.exists() else []
            if not runs:
                return self.send_json({"ok": False, "error": "no local model runs yet"}, 404)
            out_dir = runs[0]
            label = out_dir.name
            stats = json.loads((out_dir / "stats.json").read_text())
            files = {}
            for name in ("side_by_side.mp4", "side_by_side.gif", "overlay_h264.mp4",
                         "overlay.mp4", "angles.csv", "landmarks.csv",
                         "stats.json", "manifest.json"):
                if (out_dir / name).exists():
                    files[name] = f"/outputs/app_runs/{label}/{name}"
            for png in sorted((out_dir / "overlays").glob("*.png")):
                files[f"overlays/{png.name}"] = f"/outputs/app_runs/{label}/overlays/{png.name}"
            adapter = stats.get("adapter", "")
            model = "rtmw3d" if adapter == "rtmw3d" else "rtmpose"
            return self.send_json({"ok": True, "label": label, "model": model,
                                   "adapter": adapter, "view": stats.get("camera_view"),
                                   "stats": stats, "files": files,
                                   "output_dir": str(out_dir)})
        if parsed.path in ("/", "/app", "/app/"):
            return self.serve_file(ROOT / "app" / "index.html")
        if parsed.path.startswith("/outputs/"):
            rel = Path(unquote(parsed.path[len("/outputs/"):]))
            target = (ROOT / "outputs" / rel).resolve()
            if ROOT.resolve() not in target.parents and target != ROOT.resolve():
                return self.send_json({"error": "invalid path"}, 400)
            return self.serve_file(target)
        # Static project files for the app (app assets/docs), no directory listing.
        rel = Path(unquote(parsed.path.lstrip("/")))
        target = (ROOT / rel).resolve()
        if ROOT.resolve() not in target.parents:
            return self.send_json({"error": "invalid path"}, 400)
        return self.serve_file(target)

    def serve_file(self, target: Path):
        if not target.is_file():
            return self.send_json({"error": f"not found: {target.name}"}, 404)
        data = target.read_bytes()
        ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/run":
            return self.send_json({"error": "unknown endpoint"}, 404)
        q = parse_qs(parsed.query)
        model = (q.get("model") or [""])[0]
        view = (q.get("view") or ["rear"])[0]
        bout = (q.get("bout") or ["upload"])[0]
        device = (q.get("device") or ["cpu"])[0]
        if model not in ADAPTERS:
            return self.send_json({"error": "model must be rtmpose or rtmw3d"}, 400)
        if view not in VIEWS:
            return self.send_json({"error": f"invalid view {view}"}, 400)
        if device not in ("cpu", "cuda"):
            device = "cpu"
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0:
            return self.send_json({"error": "empty video upload"}, 400)
        filename = safe_name(self.headers.get("X-Filename", "video.mp4"))
        stamp = time.strftime("%Y%m%d_%H%M%S")
        model_name = "RTMW3D" if model == "rtmw3d" else "RTMPoseWholeBody"
        label = re.sub(r"[^A-Za-z0-9_-]+", "_",
                       f"{stamp}_{model_name}_{bout}_{view}")
        UPLOADS.mkdir(parents=True, exist_ok=True)
        video_path = UPLOADS / f"{label}_original_{filename}"
        remaining = length
        with open(video_path, "wb") as fh:
            while remaining:
                chunk = self.rfile.read(min(1024 * 1024, remaining))
                if not chunk:
                    break
                fh.write(chunk)
                remaining -= len(chunk)
        out_dir = OUTPUTS / label
        out_dir.mkdir(parents=True, exist_ok=True)
        cmd = [sys.executable, str(ROOT / "scripts" / "run_pose_test.py"),
               "--video", str(video_path), "--adapter", ADAPTERS[model],
               "--label", label, "--view", view, "--device", device,
               "--out", str(out_dir)]
        crop = video_crop(video_path)
        if crop:
            cmd += ["--crop", crop]
        print("Running:", " ".join(cmd), flush=True)
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        stats_path = out_dir / "stats.json"
        if proc.returncode != 0 or not stats_path.exists():
            return self.send_json({
                "ok": False, "label": label,
                "error": "local model run failed",
                "stdout_tail": proc.stdout[-4000:],
                "stderr_tail": proc.stderr[-4000:],
                "output_dir": str(out_dir),
            }, 500)
        stats = json.loads(stats_path.read_text())
        files = {}
        for name in ("side_by_side.mp4", "side_by_side.gif", "overlay_h264.mp4",
                     "overlay.mp4", "angles.csv", "landmarks.csv",
                     "stats.json", "manifest.json"):
            p = out_dir / name
            if p.exists():
                files[name] = f"/outputs/app_runs/{label}/{name}"
        for png in sorted((out_dir / "overlays").glob("*.png")):
            files[f"overlays/{png.name}"] = f"/outputs/app_runs/{label}/overlays/{png.name}"
        return self.send_json({
            "ok": True, "label": label, "model": model,
            "adapter": ADAPTERS[model], "view": view, "bout": bout,
            "stats": stats, "files": files, "output_dir": str(out_dir),
            "stdout_tail": proc.stdout[-2000:],
            "stderr_tail": proc.stderr[-2000:],
        })


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"CAI gait local app: http://{args.host}:{args.port}/app/")
    print("Upload a video, select RTMPose WholeBody or RTMW3D, then Process.")
    print("The selected model runs locally in Python and results return to the app.")
    server.serve_forever()


if __name__ == "__main__":
    main()
