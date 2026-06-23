import os
import torch
from faster_whisper import WhisperModel
from pyannote.audio import Pipeline
import torchaudio

# Fix for older pyannote versions
if not hasattr(torchaudio, "set_audio_backend"):
    torchaudio.set_audio_backend = lambda x: print(f"Torchaudio backend set to {x} (stubbed)")

# Initialize Whisper (Text)
whisper_model = WhisperModel("small", device="cpu", compute_type="int8")

# Note: You must accept terms on HF and use your token in .env
HF_TOKEN = os.getenv("HUGGINGFACE_TOKEN")
diarization_pipeline = Pipeline.from_pretrained(
    "pyannote/speaker-diarization-3.1"
)

def process_transcription(data):
    audio_path = data.get('audio_path')

    print(" [STT] Running Diarization...")
    diarization = diarization_pipeline(audio_path)

    print(" [STT] Running Transcription...")
    segments, _ = whisper_model.transcribe(audio_path, beam_size=5)

    final_transcript = []

    for segment in segments:
        mid_time = (segment.start + segment.end) / 2

        speaker = "UNKNOWN"
        for turn, _, speaker_label in diarization.itertracks(yield_label=True):
            if turn.start <= mid_time <= turn.end:
                speaker = speaker_label
                break

        final_transcript.append({
            "start": round(segment.start, 2),
            "end": round(segment.end, 2),
            "speaker": speaker,
            "text": segment.text.strip()
        })

    formatted_text = "\n".join(
        [f"[{item['start']}-{item['end']}] {item['speaker']}: {item['text']}"
         for item in final_transcript]
    )

    data['transcript'] = formatted_text
    return data