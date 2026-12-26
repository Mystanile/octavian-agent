"""Octavian's ears and voice. Both run on this Mac: nothing is sent anywhere. ../setup-voice.sh gets the models."""
import io, os, re, subprocess, tempfile, threading, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from mail import ME

os.environ['ORT_DISABLE_TELEMETRY'] = '1'      # the speech engine reports usage to Microsoft unless told not to

HOME = Path.home() / '.octavian'
VOICES = {                         # id: name. Two voices joined with + are blended half and half.
    'bm_george': 'George, British',
    'bm_fable': 'Fable, British',
    'bm_lewis': 'Lewis, British',
    'bm_george+bm_lewis': 'George and Lewis blended',
    'bm_george+am_fenrir': 'George and Fenrir blended',
    'am_michael': 'Michael, American',
    'am_fenrir': 'Fenrir, American',
    'am_onyx': 'Onyx, American',
    'mac:Daniel': 'Daniel, built into the Mac',
}
DEFAULT = 'bm_lewis'
FALLBACK = 'mac:Daniel'
SAMPLE = 'Good evening. You said you would start that lab report an hour ago. On the other hand, the page is still beautifully empty.'
_model, _loading = None, threading.Lock()
_mouth, _speaking = None, ThreadPoolExecutor(1)      # one lasting thread: on a new one, the first sentence takes 1.5 s longer


def ears():
    global _model
    with _loading:                 # the first load takes a while, so the server does it at the start
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel(str(HOME / 'whisper'), device='cpu', compute_type='int8', local_files_only=True)
    return _model


def ready(): return _model is not None and _mouth is not None


def hear(sound):
    """sound: 16-bit samples from the page, or an open sound file from the phone."""
    import numpy
    if not isinstance(sound, bytes):
        import av                                           # faster-whisper's own reader does not work with this version of av
        mono = av.AudioResampler(format='s16', layout='mono', rate=16000)
        with av.open(sound) as f: sound = b''.join(out.to_ndarray().tobytes() for part in [*f.decode(audio=0), None] for out in mono.resample(part))
    samples = numpy.frombuffer(sound, '<i2').astype('float32') / 32768
    parts, _ = ears().transcribe(samples, language='en', beam_size=2, vad_filter=True, condition_on_previous_text=False,
                                 initial_prompt='Myst is talking to Octavian about ' + ME['heard_often'] + '.')
    return ' '.join(p.text.strip() for p in parts if p.no_speech_prob < 0.8).strip()


def mouth():
    global _mouth
    if _mouth is None:
        from kokoro_onnx import Kokoro
        _mouth = Kokoro(str(HOME / 'kokoro/kokoro-v1.0.onnx'), str(HOME / 'kokoro/voices-v1.0.bin'))
    return _mouth


def _say(text, voice):
    styles = [mouth().get_voice_style(name) for name in voice.split('+')]
    return mouth().create(text, voice=sum(styles) / len(styles), speed=1.0, lang='en-gb' if voice[0] == 'b' else 'en-us')


def speak(text, voice):
    """Returns the sound as a WAV file."""
    if voice != FALLBACK:
        samples, rate = _speaking.submit(_say, text, voice).result()
        out = io.BytesIO()
        with wave.open(out, 'wb') as w:
            w.setparams((1, 2, rate, 0, 'NONE', ''))
            w.writeframes((samples.clip(-1, 1) * 32767).astype('<i2').tobytes())
        return out.getvalue()
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / 'out.wav'
        # The text goes in through stdin, so it can never be read as an option. [[ ]] would be commands to the voice.
        subprocess.run(['/usr/bin/say', '-v', 'Daniel', '-f', '-', '-o', str(out), '--data-format=LEI16@22050'],
                       input=re.sub(r'\[\[|\]\]', ' ', text).encode(), check=True, timeout=30, capture_output=True)
        return out.read_bytes()


def lend(voice, path=HOME / 'speech.sock'):
    """Lends his ears and voice to Hermes, for the phone (see ../phone_voice.py). A file socket that only Myst's account can open, not a network port."""
    import socketserver
    class Ask(socketserver.StreamRequestHandler):
        def handle(self):
            do, size = self.rfile.readline(30).split(); data = self.rfile.read(min(int(size), 30_000_000))      # the length first: the end of a message can get lost
            try: self.wfile.write(b'ok' + (hear(io.BytesIO(data)).encode() if do == b'hear' else speak(data.decode()[:4000], voice())))
            except Exception as e: self.wfile.write(b'no' + type(e).__name__.encode())
    class Door(socketserver.ThreadingMixIn, socketserver.UnixStreamServer): daemon_threads = True
    path.unlink(missing_ok=True)
    old = os.umask(0o177)
    try: door = Door(str(path), Ask)
    finally: os.umask(old)
    threading.Thread(target=door.serve_forever, daemon=True).start()
