import os
import json

# ---------------- SETTINGS ----------------
MAX_WORDS = 3        # Maximum words per group
MAX_GAP = 0.25       # Maximum gap (seconds) between words to stay in same group
MAX_DURATION = 0.7   # Maximum duration (seconds) per group
MAX_CHARS = 25       # Maximum number of characters per group
OUTPUT_FORMAT = "srt"  # "srt" or "lrc"
DISALLOWED_ENDING_CHARS = {".", ",", "!", "?", ":", ";"}

# ---------------- FUNCTIONS ----------------
def ends_with_disallowed_punctuation(text):
    return bool(text) and text[-1] in DISALLOWED_ENDING_CHARS

def split_line_into_groups(line, max_words=MAX_WORDS, max_gap=MAX_GAP,
                           max_duration=MAX_DURATION, max_chars=MAX_CHARS):
    groups = []
    words = line.get('words', [])
    if not words:
        return groups

    current_group = {
        'text': words[0]['word'],
        'start': words[0]['start'],
        'end': words[0]['end']
    }
    word_count = 1

    for i in range(1, len(words)):
        w = words[i]
        prev_w = words[i - 1]

        gap = w['start'] - prev_w['end']
        duration = w['end'] - current_group['start']
        chars = len(current_group['text'] + ' ' + w['word'])

        # Determine if we should split
        should_split = (
            word_count >= max_words or
            gap > max_gap or
            duration > max_duration or
            chars > max_chars
        )

        if should_split:
            # If group ends with punctuation, merge with next word instead
            if ends_with_disallowed_punctuation(current_group['text']):
                current_group['text'] += ' ' + w['word']
                current_group['end'] = w['end']
                word_count += 1
            else:
                groups.append(current_group)
                current_group = {
                    'text': w['word'],
                    'start': w['start'],
                    'end': w['end']
                }
                word_count = 1
        else:
            current_group['text'] += ' ' + w['word']
            current_group['end'] = w['end']
            word_count += 1

    groups.append(current_group)
    return groups

def generate_word_groups(data, max_words=MAX_WORDS, max_gap=MAX_GAP,
                         max_duration=MAX_DURATION, max_chars=MAX_CHARS):
    all_groups = []
    for line in data:
        groups = split_line_into_groups(line, max_words=max_words, max_gap=max_gap,
                                       max_duration=max_duration, max_chars=max_chars)
        all_groups.extend(groups)
    return all_groups

# ---------------- SRT / LRC EXPORT ----------------
def format_time_srt(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def format_time_lrc(seconds):
    m = int(seconds // 60)
    s = int(seconds % 60)
    cs = int((seconds - int(seconds)) * 100)  # centiseconds
    return f"[{m:02d}:{s:02d}.{cs:02d}]"

def save_srt(groups, filename):
    with open(filename, "w", encoding="utf-8") as f:
        for idx, g in enumerate(groups, start=1):
            f.write(f"{idx}\n")
            f.write(f"{format_time_srt(g['start'])} --> {format_time_srt(g['end'])}\n")
            f.write(f"{g['text']}\n\n")

def save_lrc(groups, filename):
    with open(filename, "w", encoding="utf-8") as f:
        for g in groups:
            f.write(f"{format_time_lrc(g['start'])}{g['text']}\n")

# ---------------- LOAD TEST DATA ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEST_FILE = os.path.join(BASE_DIR, "outputs", "words_2026-01-13_23-35-10.json")

with open(TEST_FILE, "r", encoding="utf-8") as f:
    test_data = json.load(f)

# ---------------- GENERATE GROUPS ----------------
groups = generate_word_groups(test_data)

# ---------------- SAVE OUTPUT ----------------
output_file = os.path.join(BASE_DIR, f"captions.{OUTPUT_FORMAT}")
if OUTPUT_FORMAT.lower() == "srt":
    save_srt(groups, output_file)
elif OUTPUT_FORMAT.lower() == "lrc":
    save_lrc(groups, output_file)
else:
    raise ValueError("Unsupported OUTPUT_FORMAT. Use 'srt' or 'lrc'.")

print(f"Saved {OUTPUT_FORMAT.upper()} file: {output_file}")
