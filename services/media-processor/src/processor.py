import subprocess
import os
import sys


def process_media(input_path):
    print(f" [system] Starting FFmpeg for: {input_path}")


    base_path = os.path.splitext(input_path)[0]
    output_path = base_path.replace("raw_media", "transcripts") + ".wav"


    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    # FFmpeg
    try:
        result = subprocess.run(
            ['ffmpeg', '-i', input_path, '-ar', '16000', '-ac', '1', output_path, '-y'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )

        if result.returncode != 0:
            print(f" [!] FFmpeg Error: {result.stderr}")
            return None

        if os.path.exists(output_path):
            print(f" [success] Created: {output_path} ({os.path.getsize(output_path)} bytes)")
            return output_path
        else:
            print(f" [!] FFmpeg finished but {output_path} is missing!")
            return None

    except Exception as e:
        print(f" [!] Subprocess failed: {e}")
        return None