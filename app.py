from flask import Flask, render_template, request, jsonify, send_file
import os
from datetime import datetime
from whisper_utils import transcribe_audio, generate_word_groups, save_srt, save_lrc
import json
import uuid

app = Flask(__name__)
os.makedirs("outputs", exist_ok=True)
os.makedirs("models", exist_ok=True)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/generate', methods=['POST'])
def generate():
    if 'audio_file' not in request.files:
        return jsonify({"error": "No file uploaded"}), 400

    audio_file = request.files['audio_file']
    language = request.form.get("language", "auto")
    output_format = request.form.get("output_format", "srt")
    max_words = int(request.form.get("max_words", 3))
    max_gap = float(request.form.get("max_gap", 0.25))
    max_duration = float(request.form.get("max_duration", 0.7))
    max_chars = int(request.form.get("max_chars", 25))

    # Unique output folder
    uid = str(uuid.uuid4())
    out_folder = os.path.join("outputs", uid)
    os.makedirs(out_folder, exist_ok=True)

    audio_path = os.path.join(out_folder, "audio.wav")
    audio_file.save(audio_path)

    # Transcribe audio
    result = transcribe_audio(audio_path, language)

    # Save word-level JSON
    output = []
    for segment in result.get("segments", []):
        words = [{"word": w["word"].strip(), "start": w["start"], "end": w["end"]} for w in segment.get("words", [])]
        if words:
            output.append({"text": segment["text"].strip(), "words": words})

    json_path = os.path.join(out_folder, "words.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    # Generate word groups
    groups = generate_word_groups(output, max_words, max_gap, max_duration, max_chars)

    # Save captions
    caption_path = os.path.join(out_folder, f"captions.{output_format.lower()}")
    if output_format.lower() == "srt":
        save_srt(groups, caption_path)
    else:
        save_lrc(groups, caption_path)

    # Return the caption file path for download
    return jsonify({"download_url": f"/download/{uid}/{os.path.basename(caption_path)}"})

@app.route('/download/<uid>/<filename>')
def download(uid, filename):
    path = os.path.join("outputs", uid, filename)
    if not os.path.exists(path):
        return "File not found", 404
    return send_file(path, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
