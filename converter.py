#!/usr/bin/env python3

import os
import subprocess
import json
import sys

ROOT_DIR = "."
OUTPUT_DIR = "./converted"
CHECKPOINT_FILE = "checkpoint.json"

SUPPORTED_FORMATS = (".m4b", ".m4a", ".mp3", ".mp4")

USE_TARGET_SIZE = False
TARGET_SIZE_MB = 50
AUDIO_BITRATE = "128k"

MIN_BITRATE = 96000

FFMPEG_BIN = "ffmpeg"
FFPROBE_BIN = "ffprobe"


def load_checkpoint():
    if os.path.exists(CHECKPOINT_FILE):
        with open(CHECKPOINT_FILE, "r") as f:
            return json.load(f)
    return {"done": []}


def save_checkpoint(data):
    with open(CHECKPOINT_FILE, "w") as f:
        json.dump(data, f, indent=2)


def prompt_settings():
    global USE_TARGET_SIZE, TARGET_SIZE_MB, AUDIO_BITRATE

    print("🎚️ Choose mode:")
    print("1) Presets")
    print("2) Custom bitrate")
    print("3) Target size")

    choice = input("Choice: ").strip()

    if choice == "1":
        presets = {
            "1": "64k",
            "2": "128k",
            "3": "192k",
            "4": "48k",
            "5": "32k"
        }
        p = input("Preset (1–5): ").strip()
        AUDIO_BITRATE = presets.get(p, "128k")
        USE_TARGET_SIZE = False

    elif choice == "2":
        br = input("Bitrate (e.g. 128k): ").strip()
        if br.isdigit():
            br += "k"
        AUDIO_BITRATE = br if br.endswith("k") else "128k"
        USE_TARGET_SIZE = False

    elif choice == "3":
        try:
            TARGET_SIZE_MB = float(input("Target MB: "))
        except:
            TARGET_SIZE_MB = 50
        USE_TARGET_SIZE = True

    else:
        AUDIO_BITRATE = "128k"
        USE_TARGET_SIZE = False


def run(cmd):
    return subprocess.run(cmd).returncode == 0


def get_duration(path):
    result = subprocess.run(
        [FFPROBE_BIN, "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", path],
        stdout=subprocess.PIPE, text=True
    )
    try:
        return float(result.stdout.strip())
    except:
        return 0


def calculate_bitrate(path):
    dur = get_duration(path)
    if dur <= 0:
        return AUDIO_BITRATE
    bits = TARGET_SIZE_MB * 8 * 1024 * 1024
    return str(max(32000, min(int(bits / dur), 320000)))


def get_chapters(path):
    result = subprocess.run(
        [FFPROBE_BIN, "-v", "error", "-print_format", "json", "-show_chapters", path],
        stdout=subprocess.PIPE, text=True
    )
    try:
        return json.loads(result.stdout).get("chapters", [])
    except:
        return []


def convert(input_path, output_path, extra):
    bitrate = calculate_bitrate(input_path) if USE_TARGET_SIZE else AUDIO_BITRATE

    cmd = [
        FFMPEG_BIN, "-y", "-i", input_path,
        "-vn", "-c:a", "libmp3lame",
        "-b:a", bitrate
    ] + extra + [output_path]

    return run(cmd)


def process(path, checkpoint):
    abspath = os.path.abspath(path)

    if abspath in checkpoint["done"]:
        return

    name = os.path.splitext(os.path.basename(path))[0]
    out_dir = os.path.join(OUTPUT_DIR, name)
    os.makedirs(out_dir, exist_ok=True)

    chapters = get_chapters(path)

    if chapters and path.endswith(".m4b"):
        for i, ch in enumerate(chapters, 1):
            out = os.path.join(out_dir, f"{i:02d}.mp3")
            if not os.path.exists(out):
                convert(path, out, ["-ss", ch["start_time"], "-to", ch["end_time"]])
    else:
        out = os.path.join(out_dir, name + ".mp3")
        if not os.path.exists(out):
            convert(path, out, [])

    checkpoint["done"].append(abspath)
    save_checkpoint(checkpoint)


def scan():
    for root, _, files in os.walk(ROOT_DIR):
        for f in files:
            if f.lower().endswith(SUPPORTED_FORMATS):
                yield os.path.join(root, f)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    checkpoint = load_checkpoint()

    for f in scan():
        process(f, checkpoint)


def run_conversion():
    prompt_settings()
    main()