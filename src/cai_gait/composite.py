"""Side-by-side composite rendering: original | overlay | live graph.

Smoothness note: pose models may run on every Nth source frame
(frame_stride > 1), but the composite video is rendered at the FULL
source frame rate, linearly interpolating landmark positions between
sampled frames. Encoding only the sampled frames (e.g. 15 fps from a
29.97 fps source) keeps the duration correct but makes motion drag /
stutter compared with the original.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

COLOURS = {"left": (255, 200, 60), "right": (120, 255, 80)}  # BGR-ish


def ffmpeg_exe():
    # Prefer the bundled static binary when available; conda ffmpeg on
    # Windows can be broken by a corrupt fontconfig DLL.
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg") or "ffmpeg"


def ffmpeg_writer(path, width, height, fps):
    cmd = [ffmpeg_exe(), "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(fps),
           "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "23", "-movflags", "+faststart", str(path)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def draw_landmarks(cv2, img, pts, crop):
    x0, y0 = crop[0], crop[1]
    for side in ("left", "right"):
        colour = COLOURS[side][::-1]

        def pt(part):
            x, y = pts[f"{side}_{part}"]
            return (int(x - x0), int(y - y0))

        for a, b in (("knee", "ankle"), ("ankle", "heel"),
                     ("heel", "big_toe"), ("small_toe", "big_toe")):
            cv2.line(img, pt(a), pt(b), colour, 2)
        for part in ("knee", "ankle", "heel", "big_toe", "small_toe"):
            cv2.circle(img, pt(part), 4, colour, -1)
    return img


def label_panel(cv2, img, text, colour):
    """Coloured label ('original' blue, model name purple) on a banner."""
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)
    banner = img.copy()
    cv2.rectangle(banner, (4, 4), (tw + 20, th + 20), (20, 20, 20), -1)
    cv2.addWeighted(banner, 0.55, img, 0.45, 0, img)
    cv2.putText(img, text, (12, th + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                (0, 0, 0), 4, cv2.LINE_AA)  # dark outline/shadow
    cv2.putText(img, text, (12, th + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.75,
                colour, 2, cv2.LINE_AA)
    return img


def graph_panel(cv2, np, width, height, series, t_now, title):
    panel = np.full((height, width, 3), 255, np.uint8)
    cv2.putText(panel, title, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (30, 30, 30), 1, cv2.LINE_AA)
    cv2.putText(panel, "angle proxy (deg), inversion +", (10, 46),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (90, 90, 90), 1, cv2.LINE_AA)
    left, right, top, bottom = 45, width - 15, 60, height - 70
    all_a = [a for s in series.values() for a in s[1] if a is not None]
    lo, hi = (min(-20.0, min(all_a)), max(60.0, max(all_a))) if all_a else (-20.0, 60.0)
    t_max = max([s[0][-1] for s in series.values() if s[0]] + [1.0])

    def xy(t, a):
        return (int(left + (right - left) * t / t_max),
                int(bottom - (bottom - top) * (a - lo) / (hi - lo)))

    cv2.rectangle(panel, (left, top), (right, bottom), (200, 200, 200), 1)
    _, y0 = xy(0, 0)
    cv2.line(panel, (left, y0), (right, y0), (160, 160, 160), 1)
    cv2.putText(panel, "0", (left - 18, y0 + 4), cv2.FONT_HERSHEY_SIMPLEX,
                0.45, (90, 90, 90), 1, cv2.LINE_AA)
    for side, (ts, angles) in series.items():
        colour = COLOURS[side][::-1]
        pts = [xy(t, a) for t, a in zip(ts, angles)
               if a is not None and t <= t_now]
        for p, q in zip(pts, pts[1:]):
            cv2.line(panel, p, q, colour, 2)
        if pts:
            cv2.circle(panel, pts[-1], 5, colour, -1)
        cv2.putText(panel, side,
                    (left + (0 if side == "left" else 70), bottom + 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, colour, 2, cv2.LINE_AA)
    cx, _ = xy(t_now, 0)
    cv2.line(panel, (cx, top), (cx, bottom), (60, 60, 220), 1)
    cv2.putText(panel, f"t = {t_now:.1f} s", (left, bottom + 48),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 30, 30), 1, cv2.LINE_AA)
    cv2.putText(panel, "noise-dominated at this range",
                (left + 110, bottom + 48), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                (150, 60, 60), 1, cv2.LINE_AA)
    return panel


def interpolate_points(sampled, t):
    """Linear interpolation of landmark dicts.

    ``sampled`` is a sorted list of (time_s, {name: (x, y)}).
    """
    if t <= sampled[0][0]:
        return sampled[0][1]
    if t >= sampled[-1][0]:
        return sampled[-1][1]
    for (t0, p0), (t1, p1) in zip(sampled, sampled[1:]):
        if t0 <= t <= t1:
            f = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            return {k: (p0[k][0] + f * (p1[k][0] - p0[k][0]),
                        p0[k][1] + f * (p1[k][1] - p0[k][1]))
                    for k in p0 if k in p1}
    return sampled[-1][1]


def composite_frame(cv2, np, frame, pts, crop, series, t, title, model,
                    panel_h=460, graph_w=520):
    crop_w, crop_h = crop[2] - crop[0], crop[3] - crop[1]
    panel_w = int(crop_w * panel_h / crop_h)
    cropped = cv2.resize(frame[crop[1]:crop[3], crop[0]:crop[2]],
                         (panel_w, panel_h))
    scale = panel_h / crop_h
    scaled = {k: (crop[0] + (x - crop[0]) * scale,
                  crop[1] + (y - crop[1]) * scale)
              for k, (x, y) in pts.items()}
    overlay = draw_landmarks(cv2, cropped.copy(), scaled, crop)
    label_panel(cv2, cropped, "original", (255, 90, 0))    # blue (BGR)
    label_panel(cv2, overlay, model, (230, 60, 200))       # purple (BGR)
    graph = graph_panel(cv2, np, graph_w, panel_h, series, t, title)
    return np.hstack([cropped, overlay, graph]), overlay


def build_composite(cv2, np, video_path, sampled, series, crop, title,
                    model, mp4_path=None, gif_path=None, overlay_path=None,
                    panel_h=460, graph_w=520, gif_seconds=8.0, gif_fps=12,
                    gif_width=600):
    """Render composite at FULL source fps (smooth), interpolating
    landmarks between sampled frames. ``sampled`` times are relative
    to the video/segment start. Returns dict of written paths/frames.
    """
    cap = cv2.VideoCapture(str(video_path))
    fps = cap.get(cv2.CAP_PROP_FPS) or 29.97
    duration = sampled[-1][0]
    n_frames = int(round(duration * fps)) + 1
    crop_w, crop_h = crop[2] - crop[0], crop[3] - crop[1]
    panel_w = int(crop_w * panel_h / crop_h)
    total_w = panel_w * 2 + graph_w
    total_w += total_w % 2
    writer = ffmpeg_writer(mp4_path, total_w, panel_h, fps) if mp4_path else None
    ov_writer = (ffmpeg_writer(overlay_path, panel_w + panel_w % 2,
                               panel_h, fps) if overlay_path else None)
    gif_frames = []
    gif_every = max(1, round(fps / gif_fps))  # 12 fps, real-time delays, <3 MB target
    written = 0
    for idx in range(n_frames):
        ok, frame = cap.read()
        if not ok:
            break
        t = idx / fps
        pts = interpolate_points(sampled, t)
        composite, overlay = composite_frame(
            cv2, np, frame, pts, crop, series, t, title, model,
            panel_h=panel_h, graph_w=graph_w)
        if composite.shape[1] < total_w:
            composite = np.pad(
                composite, ((0, 0), (0, total_w - composite.shape[1]), (0, 0)),
                mode="edge")
        if writer:
            writer.stdin.write(composite.tobytes())
        if ov_writer:
            ov = overlay
            if ov.shape[1] % 2:
                ov = np.pad(ov, ((0, 0), (0, 1), (0, 0)), mode="edge")
            ov_writer.stdin.write(ov.tobytes())
        if gif_path and idx % gif_every == 0 and t <= gif_seconds:
            gif_frames.append(cv2.resize(
                composite, (gif_width, int(gif_width * panel_h / total_w))))
        written += 1
    cap.release()
    for w in (writer, ov_writer):
        if w:
            w.stdin.close()
            w.wait()
    if gif_path and gif_frames:
        h, w = gif_frames[0].shape[:2]
        proc = subprocess.Popen(
            [ffmpeg_exe(), "-y", "-v", "error", "-f", "rawvideo",
             "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps / gif_every),
             "-i", "-", "-vf",
             "split[s0][s1];[s0]palettegen=max_colors=64[p];"
             "[s1][p]paletteuse=dither=bayer:bayer_scale=4", str(gif_path)],
            stdin=subprocess.PIPE)
        for fr in gif_frames:
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        proc.wait()
    return {"frames": written, "fps": fps, "duration_s": written / fps,
            "mp4": str(mp4_path) if mp4_path else None,
            "gif": str(gif_path) if gif_path else None,
            "overlay": str(overlay_path) if overlay_path else None}
