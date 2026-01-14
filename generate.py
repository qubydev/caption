import argparse
import os
import json
import logging
from datetime import datetime
import whisper

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("audio_file")
    args = parser.parse_args()

    os.makedirs("outputs", exist_ok=True)
    os.makedirs("logs", exist_ok=True)

    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_path = os.path.join("outputs", f"words_{timestamp}.json")
    log_path = os.path.join("logs", f"run_{timestamp}.log")

    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )

    logging.info("Loading model")
    model = whisper.load_model(
        "turbo",
        download_root="./models"
    )

    logging.info(f"Transcribing file: {args.audio_file}")
    result = model.transcribe(
        args.audio_file,
        verbose=False,
        word_timestamps=True
    )

    output = []

    for segment in result.get("segments", []):
        words = []
        for w in segment.get("words", []):
            words.append({
                "word": w["word"].strip(),
                "start": w["start"],
                "end": w["end"]
            })

        if words:
            output.append({
                "text": segment["text"].strip(),
                "words": words
            })

    with open(output_path, "w") as f:
        json.dump(output, f, indent=2)

    logging.info(f"Word timestamps saved to {output_path}")

if __name__ == "__main__":
    main()
