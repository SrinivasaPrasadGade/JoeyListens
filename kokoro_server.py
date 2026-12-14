"""Kokoro read-aloud voices for JoeyListens: one long-lived process, run by Kokoro's own venv python.

  kokoro_server.py <dir>    loads <dir>/kokoro-v1.0.fp16.onnx and <dir>/voices-v1.0.bin, then answers stdin
                            one JSON line at a time: {"id", "text", "voice", "speed", "out"} writes a 24 kHz
                            16-bit mono WAV to "out" and prints {"id", "ok"} (or "error") on one line.

Speech stays on this Mac: the model runs here, and nothing is sent anywhere.
"""
import json
import os
import sys
import wave

MODEL, VOICES = 'kokoro-v1.0.fp16.onnx', 'voices-v1.0.bin'
LANGS = {'a': 'en-us', 'b': 'en-gb', 'e': 'es', 'f': 'fr-fr', 'h': 'hi', 'i': 'it', 'p': 'pt-br', 'j': 'ja', 'z': 'cmn'}


def lang(voice):
    """Kokoro voices start with their language: af_heart is American English, bf_emma British."""
    return LANGS.get(voice[:1], 'en-us')


def write_wav(path, samples, rate):
    import numpy as np
    pcm = (np.clip(samples, -1, 1) * 32767).astype('<i2').tobytes()
    part = path + '.part'
    with wave.open(part, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
    os.replace(part, path)   # a half-written file never looks made


def main():
    folder = sys.argv[1]
    from kokoro_onnx import Kokoro
    kokoro = Kokoro(os.path.join(folder, MODEL), os.path.join(folder, VOICES))
    voices = set(kokoro.get_voices())
    print(json.dumps({'ready': True, 'voices': sorted(voices)}), flush=True)
    for line in sys.stdin:
        ask = {}
        try:
            ask = json.loads(line)
            voice = ask.get('voice') if ask.get('voice') in voices else 'af_heart'
            speed = min(2.0, max(0.5, float(ask.get('speed') or 1)))
            samples, rate = kokoro.create(str(ask['text'])[:2000], voice=voice, speed=speed, lang=lang(voice))
            write_wav(ask['out'], samples, rate)
            print(json.dumps({'id': ask.get('id'), 'ok': True}), flush=True)
        except Exception as e:   # one bad sentence must not end the voice: JoeyListens says it with the system voice instead
            print(json.dumps({'id': ask.get('id'), 'error': str(e)[:200]}), flush=True)


if __name__ == '__main__':
    main()
