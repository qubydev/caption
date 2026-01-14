import whisper
import os

# Default word breaking settings
DEFAULT_MAX_WORDS = 3
DEFAULT_MAX_GAP = 0.25
DEFAULT_MAX_DURATION = 0.7
DEFAULT_MAX_CHARS = 25
DISALLOWED_ENDING_CHARS = {".", ",", "!", "?", ":", ";"}

# ---------------- Word Breaking ----------------
def clean_punctuation(group):
    g_text = group['text'].strip()

    while g_text and g_text[-1] in DISALLOWED_ENDING_CHARS:
        g_text = g_text[:-1].strip()
    
    group['text'] = g_text
    return group


def split_line_into_groups(line, max_words=DEFAULT_MAX_WORDS, max_gap=DEFAULT_MAX_GAP,
                           max_duration=DEFAULT_MAX_DURATION, max_chars=DEFAULT_MAX_CHARS):
    groups = []
    words = line.get('words', [])
    if not words:
        return groups

    current_group = {'text': words[0]['word'], 'start': words[0]['start'], 'end': words[0]['end']}
    word_count = 1

    for i in range(1, len(words)):
        w = words[i]
        prev_w = words[i-1]
        gap = w['start'] - prev_w['end']
        duration = w['end'] - current_group['start']
        chars = len(current_group['text'] + ' ' + w['word'])
        should_split = word_count >= max_words or gap > max_gap or duration > max_duration or chars > max_chars

        if should_split:
            groups.append(clean_punctuation(current_group))
            current_group = {'text': w['word'], 'start': w['start'], 'end': w['end']}
            word_count = 1
        else:
            current_group['text'] += ' ' + w['word']
            current_group['end'] = w['end']
            word_count += 1

    groups.append(clean_punctuation(current_group))
    return groups

def generate_word_groups(data, max_words=DEFAULT_MAX_WORDS, max_gap=DEFAULT_MAX_GAP,
                         max_duration=DEFAULT_MAX_DURATION, max_chars=DEFAULT_MAX_CHARS):
    all_groups = []
    for line in data:
        all_groups.extend(split_line_into_groups(line, max_words, max_gap, max_duration, max_chars))
    return all_groups

# ---------------- Caption Export ----------------
def format_time_srt(seconds):
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    ms = int((seconds - int(seconds)) * 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

def format_time_lrc(seconds):
    m = int(seconds // 60)
    s = int(seconds % 60)
    cs = int((seconds - int(seconds)) * 100)
    return f"[{m:02d}:{s:02d}.{cs:02d}]"

def save_srt(groups, filename):
    with open(filename, "w", encoding="utf-8") as f:
        for idx, g in enumerate(groups, start=1):
            print(f"Writing SRT caption {idx}: {g['text']}")
            f.write(f"{idx}\n")
            f.write(f"{format_time_srt(g['start'])} --> {format_time_srt(g['end'])}\n")
            f.write(f"{g['text']}\n\n")

def save_lrc(groups, filename):
    with open(filename, "w", encoding="utf-8") as f:
        for g in groups:
            f.write(f"{format_time_lrc(g['start'])}{g['text']}\n")

# ---------------- Whisper ----------------
_model_cache = {}

def load_model(model_name="turbo"):
    if model_name not in _model_cache:
        os.makedirs("models", exist_ok=True)
        _model_cache[model_name] = whisper.load_model(model_name, download_root="./models")
    return _model_cache[model_name]

def transcribe_audio(file_path, language="auto"):
    model = load_model()
    return model.transcribe(file_path, language=None if language=="auto" else language, word_timestamps=True, verbose=True)
