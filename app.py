"""
Flask app for Cobra Pose (Bhujangasana) analysis.
Routes:
  GET  /              - landing page (upload / record)
  POST /upload        - accept media, run analysis, return redirect URL
  GET  /result/<id>   - show the result page
  GET  /media/<path>  - serve uploaded media + generated images
"""

import os
import uuid
import json
import shutil
from flask import (
    Flask, render_template, request, jsonify,
    send_from_directory, url_for, redirect, abort
)
from werkzeug.utils import secure_filename

from src.pose_analyzer import analyze_video, analyze_image
from src.feedback import get_gemini_feedback

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024  # 100 MB

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)


def _session_dir(session_id):
    safe = secure_filename(session_id)
    return os.path.join(DATA_DIR, safe)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "media" not in request.files:
        return jsonify({"error": "No media file uploaded"}), 400

    media_file = request.files["media"]
    media_type = request.form.get("type", "").strip().lower()

    if media_type not in ("video", "photo"):
        return jsonify({"error": "Missing or invalid 'type' field"}), 400

    if media_file.filename == "":
        return jsonify({"error": "Empty filename"}), 400

    session_id = uuid.uuid4().hex[:12]
    sdir = _session_dir(session_id)
    os.makedirs(sdir, exist_ok=True)

    filename = secure_filename(media_file.filename) or (
        "upload.mp4" if media_type == "video" else "upload.jpg"
    )
    input_path = os.path.join(sdir, filename)
    media_file.save(input_path)

    try:
        if media_type == "video":
            result = analyze_video(input_path, save_frames_dir=sdir)
            result["mode"] = "video"
        else:
            result = analyze_image(input_path, save_frames_dir=sdir)
            result["mode"] = "photo"

        # Generate coach's feedback (skips if pose invalid - uses simple text)
        if not result.get("pose_invalid"):
            try:
                result["feedback"] = get_gemini_feedback(result)
            except Exception as e:
                print(f"[upload] feedback error: {e!r}")
                result["feedback"] = "Coach's feedback unavailable for this attempt."
        else:
            result["feedback"] = result.get("low_quality_message",
                                            "Please re-record from the side.")

        with open(os.path.join(sdir, "result.json"), "w") as f:
            json.dump(_serializable(result), f)

        return jsonify({"redirect": url_for("show_result", session_id=session_id)})

    except Exception as e:
        print(f"[upload] analysis error: {e!r}")
        return jsonify({"error": f"Analysis failed: {e}"}), 500


def _serializable(d):
    """Convert paths to relative URLs the result page can fetch via /media/<path>."""
    out = dict(d)
    # Map source path keys to the URL keys the result template expects.
    url_key_map = {"best_frame_path": "best_frame_url", "annotated_path": "annotated_url"}
    for src_key, url_key in url_key_map.items():
        v = out.get(src_key)
        if v:
            out[url_key] = _media_url(v)
    paths = out.get("step_image_paths") or {}
    out["step_image_urls"] = {k: _media_url(v) for k, v in paths.items() if v}
    return out


def _media_url(abs_path):
    rel = os.path.relpath(abs_path, DATA_DIR)
    return url_for("serve_media", path=rel)


@app.route("/result/<session_id>")
def show_result(session_id):
    sdir = _session_dir(session_id)
    rfile = os.path.join(sdir, "result.json")
    if not os.path.isfile(rfile):
        abort(404)
    with open(rfile) as f:
        result = json.load(f)
    return render_template("result.html", result=result)


@app.route("/media/<path:path>")
def serve_media(path):
    return send_from_directory(DATA_DIR, path)


@app.errorhandler(413)
def too_large(e):
    return jsonify({"error": "File too large (max 100 MB)"}), 413


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
