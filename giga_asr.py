#!/usr/bin/env python3
"""Распознавание русской речи GigaAM v3 (Сбер, MIT) через onnx-asr, на CPU.
Вход: путь к WAV 16 кГц моно. Выход: текст в stdout (UTF-8). Ошибка — код 1 и текст в stderr.
Короткое (до 22 с) идёт целиком, длинное режется по паузам silero-VAD на куски до 20 с."""
import os, sys, wave

os.environ.setdefault("HF_HUB_OFFLINE", "1")          # модель уже в кэше — в сеть не ходим
os.environ.setdefault("HF_HOME", os.path.join(os.path.dirname(os.path.abspath(__file__)), "hf"))
THREADS = int(os.environ.get("GIGA_THREADS", "4"))
SHORT_S = 22.0

def main(path):
    import onnxruntime as ort
    import onnx_asr
    with wave.open(path, "rb") as w:
        secs = w.getnframes() / float(w.getframerate())
    so = ort.SessionOptions()
    so.intra_op_num_threads = THREADS
    so.inter_op_num_threads = 1
    model = onnx_asr.load_model("gigaam-v3-e2e-rnnt", quantization="int8", sess_options=so)
    if secs <= SHORT_S:
        text = model.recognize(path)
    else:
        vad = onnx_asr.load_vad("silero", sess_options=so)
        segs = model.with_vad(vad, max_speech_duration_s=20, batch_size=4).recognize(path)
        text = " ".join(s.text.strip() for s in segs if s.text and s.text.strip())
    sys.stdout.buffer.write((text or "").strip().encode("utf-8"))

if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except Exception as e:                              # noqa: BLE001
        sys.stderr.write("giga_asr: %s: %s\n" % (type(e).__name__, e))
        sys.exit(1)
