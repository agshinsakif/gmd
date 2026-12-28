"""Small personal YouTube to MP3 downloader (Flask + yt-dlp)."""
import shutil
import socket
import tempfile
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse

import deno
import imageio_ffmpeg
import yt_dlp
from flask import Flask, abort, jsonify, render_template, request, send_file

PORT = 8000
KEEP_SECONDS = 60 * 60  # delete finished files after 1 hour
ALLOWED_HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com",
                 "music.youtube.com", "youtu.be"}

app = Flask(__name__)
jobs = {}


def is_youtube(url):
    parts = urlparse(url)
    return parts.scheme in ("http", "https") and parts.hostname in ALLOWED_HOSTS


def clean_old_jobs():
    for job_id, job in list(jobs.items()):
        finished = job["status"] in ("done", "error")
        if finished and time.time() - job["created"] > KEEP_SECONDS:
            shutil.rmtree(job["folder"], ignore_errors=True)
            jobs.pop(job_id, None)


def download(job_id, url):
    job = jobs[job_id]

    def on_progress(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total:
                # downloading is 0-90%, converting is the rest
                job["percent"] = min(90, int(d.get("downloaded_bytes", 0) * 90 / total))
        elif d["status"] == "finished":
            job["status"] = "converting"
            job["percent"] = 95

    options = {
        "format": "bestaudio/best",
        "outtmpl": str(Path(job["folder"]) / "%(title).150B.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_color": True,
        "progress_hooks": [on_progress],
        "ffmpeg_location": imageio_ffmpeg.get_ffmpeg_exe(),
        "js_runtimes": {"deno": {"path": deno.find_deno_bin()}},
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }],
    }
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([url])
        mp3 = next(Path(job["folder"]).glob("*.mp3"))
        job.update(status="done", percent=100, file=str(mp3), name=mp3.name)
    except Exception as error:
        job.update(status="error", message=str(error)[:300])


@app.get("/")
def home():
    return render_template("index.html")


@app.post("/start")
def start():
    url = (request.get_json(silent=True) or {}).get("url", "").strip()
    if not is_youtube(url):
        return jsonify(error="Please paste a YouTube link."), 400
    clean_old_jobs()
    job_id = uuid.uuid4().hex
    jobs[job_id] = {"status": "downloading", "percent": 0, "created": time.time(),
                    "folder": tempfile.mkdtemp(prefix="mp3-")}
    threading.Thread(target=download, args=(job_id, url), daemon=True).start()
    return jsonify(id=job_id)


@app.get("/progress/<job_id>")
def progress(job_id):
    job = jobs.get(job_id) or abort(404)
    return jsonify({k: job.get(k) for k in ("status", "percent", "name", "message")})


@app.get("/file/<job_id>")
def get_file(job_id):
    job = jobs.get(job_id)
    if not job or job["status"] != "done":
        abort(404)
    return send_file(job["file"], mimetype="audio/mpeg",
                     as_attachment=True, download_name=job["name"])


def local_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


if __name__ == "__main__":
    print(f"\n  On this computer: http://localhost:{PORT}")
    print(f"  On your iPhone:   http://{local_ip()}:{PORT}\n")
    app.run(host="0.0.0.0", port=PORT)
