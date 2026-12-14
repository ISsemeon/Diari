"""Локальная расшифровка Whisper. Аудио никуда не отправляется."""
import os
import sys
from pathlib import Path

# ffmpeg лежит рядом с python.exe в .venv\Scripts (его кладёт install)
os.environ["PATH"] = str(Path(sys.executable).parent) + os.pathsep + os.environ.get("PATH", "")

_model = None


def _load(name: str):
    global _model
    if _model is None:
        import torch
        import whisper
        device = "cuda" if torch.cuda.is_available() else "cpu"
        print(f"    Whisper {name} на {'видеокарте' if device == 'cuda' else 'процессоре'}…")
        _model = whisper.load_model(name, device=device)
    return _model


def transcribe(path: Path, model_name: str, lang: str) -> str:
    model = _load(model_name)
    res = model.transcribe(str(path), language=lang or None,
                           fp16=model.device.type == "cuda", verbose=None,
                           condition_on_previous_text=False,
                           no_speech_threshold=0.6, compression_ratio_threshold=2.2)
    return res["text"].strip()
