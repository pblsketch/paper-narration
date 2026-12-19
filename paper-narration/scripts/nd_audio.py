"""낭독 엔진과 음성 만들기.

render(items, out_mp3)는 문장과 쉼을 차례로 합성해 MP3 한 파일로 잇고,
문장마다 시작 시각을 담은 자막 목록을 돌려준다. 시각은 실제로 이어 붙인 샘플 수로 계산하므로
엔진과 상관없이 정확하다.
"""
import os
import shlex
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nd_config  # noqa: E402

SUPERTONIC_REPOS = {"supertonic-3": "Supertone/supertonic-3", "supertonic-2": "Supertone/supertonic-2"}
SUPERTONIC_LANGS = {
    "supertonic-2": ["ko", "en", "es", "pt", "fr"],
    "supertonic-3": ["en", "ko", "ja", "ar", "bg", "cs", "da", "de", "el", "es", "et", "fi", "fr", "hi", "hr",
                     "hu", "id", "it", "lt", "lv", "nl", "pl", "pt", "ro", "ru", "sk", "sl", "sv", "tr", "uk", "vi"],
}
MODEL_FILES = ["onnx/tts.json", "onnx/unicode_indexer.json", "onnx/duration_predictor.onnx",
               "onnx/text_encoder.onnx", "onnx/vector_estimator.onnx", "onnx/vocoder.onnx", "LICENSE"] + \
              [f"voice_styles/{v}.json" for v in nd_config.VOICES]


def read_wav(path):
    with wave.open(path, 'rb') as w:
        sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        a = np.frombuffer(raw, '<i2').astype(np.float32) / 32768
    elif sw == 4:
        a = np.frombuffer(raw, '<i4').astype(np.float32) / 2147483648
    elif sw == 1:
        a = (np.frombuffer(raw, np.uint8).astype(np.float32) - 128) / 128
    else:
        raise ValueError(f'지원하지 않는 WAV 형식: {sw * 8}bit')
    if ch > 1:
        a = a.reshape(-1, ch).mean(axis=1)
    return a, sr


class Supertonic:
    def __init__(self, cfg):
        from supertonic_helper import load_text_to_speech, load_voice_style
        e = cfg['engine']
        md = nd_config.model_dir(cfg)
        if not os.path.exists(os.path.join(md, 'onnx', 'vocoder.onnx')):
            raise SystemExit(f'모델이 없어요: {md}  먼저 `python3 nangdok.py setup-model`을 실행하세요.')
        self.langs = SUPERTONIC_LANGS[e['name']]
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            self.tts = load_text_to_speech(os.path.join(md, 'onnx'))
        vs = lambda n: load_voice_style([os.path.join(md, 'voice_styles', f'{n}.json')])  # noqa: E731
        self.styles = {'default': vs(e['voice']), 'en': vs(e['en_voice'] or e['voice'])}
        self.steps = int(e['steps'])
        self.sr = self.tts.sample_rate

    def synth(self, text, lang):
        lang = lang if lang in self.langs else 'en'
        st = self.styles['en'] if lang == 'en' else self.styles['default']
        # 모델 기본 속도 1.05로 합성하고, 파일 속도는 이어 붙인 뒤 ffmpeg로 한꺼번에 바꾼다
        wav, dur = self.tts(text, lang, st, self.steps, 1.05)
        return wav[0, :int(self.sr * float(np.sum(dur)))].astype(np.float32), self.sr


class Command:
    """아무 명령줄 낭독 프로그램이나 쓴다. 명령은 {text_file}의 글을 읽어 {out_wav}에 WAV로 저장해야 한다."""

    def __init__(self, cfg):
        e = cfg['engine']
        self.tpl, self.voice = e['command'], e.get('voice') or ''
        self.sr = None

    def synth(self, text, lang):
        with tempfile.TemporaryDirectory() as d:
            tf, of = os.path.join(d, 'in.txt'), os.path.join(d, 'out.wav')
            open(tf, 'w', encoding='utf-8').write(text)
            cmd = self.tpl.format(text_file=shlex.quote(tf), out_wav=shlex.quote(of),
                                  lang=shlex.quote(lang), voice=shlex.quote(self.voice))
            r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            if r.returncode or not os.path.exists(of):
                raise RuntimeError(f'낭독 명령 실패: {r.stderr[-500:]}')
            if not open(of, 'rb').read(4) == b'RIFF':
                conv = os.path.join(d, 'conv.wav')
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', of, '-ac', '1', conv], check=True)
                of = conv
            return read_wav(of)


class Qwen3:
    """Qwen3-TTS CustomVoice (Apache-2.0). pip install qwen-tts soundfile 필요. GPU 권장, CPU는 매우 느림."""
    LANG = {'ko': 'Korean', 'en': 'English', 'ja': 'Japanese', 'zh': 'Chinese', 'de': 'German', 'fr': 'French',
            'ru': 'Russian', 'pt': 'Portuguese', 'es': 'Spanish', 'it': 'Italian'}

    def __init__(self, cfg):
        try:
            import torch
            from qwen_tts import Qwen3TTSModel
        except ImportError:
            raise SystemExit('qwen3-tts를 쓰려면 먼저: pip install qwen-tts soundfile')
        e = cfg['engine']
        dev = e.get('device') or 'auto'
        if dev == 'auto':
            dev = 'cuda:0' if torch.cuda.is_available() else 'cpu'
        if dev == 'cuda':
            dev = 'cuda:0'
        dtype = torch.bfloat16 if dev.startswith('cuda') else torch.float32
        self.m = Qwen3TTSModel.from_pretrained(e.get('qwen_model') or 'Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice',
                                               device_map=dev, dtype=dtype)
        self.voice, self.en_voice = e['voice'].lower(), (e['en_voice'] or e['voice']).lower()
        self.sr = None

    def synth(self, text, lang):
        wavs, sr = self.m.generate_custom_voice(text=text, language=self.LANG.get(lang, 'Korean'),
                                                speaker=self.en_voice if lang == 'en' else self.voice)
        return np.asarray(wavs[0], dtype=np.float32), sr


def make_engine(cfg):
    n = cfg['engine']['name']
    return Command(cfg) if n == 'command' else Qwen3(cfg) if n == 'qwen3-tts' else Supertonic(cfg)


def atempo_chain(speed):
    parts, s = [], float(speed)
    while s > 2.0:
        parts.append(2.0)
        s /= 2.0
    while s < 0.5:
        parts.append(0.5)
        s /= 0.5
    parts.append(s)
    return ','.join(f'atempo={p:.4f}' for p in parts)


def _resample(a, sr_from, sr_to):
    if sr_from == sr_to:
        return a
    with tempfile.TemporaryDirectory() as d:
        i, o = os.path.join(d, 'i.wav'), os.path.join(d, 'o.wav')
        _write(i, a, sr_from)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', i, '-ar', str(sr_to), '-ac', '1', o], check=True)
        return read_wav(o)[0]


def _write(path, a, sr):
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())


def render(engine, items, out_mp3, speed=1.0, pause=0.35, bitrate='64k', progress=None):
    """items: [{'text','lang','flag'}] 또는 float(쉼, 초). 반환 (자막 [[시작초, 문장, 표시]], 길이초).
    표시 비트: 1 문단 시작, 4 퀴즈 정답(들리기 전까지 흐리게), 8 안내 문구."""
    caps, n = [], 0
    with tempfile.TemporaryDirectory() as d:
        raw = os.path.join(d, 'all.wav')
        w, sr = None, None
        texts = [it for it in items if not isinstance(it, (int, float))]
        done = 0
        for it in items:
            if isinstance(it, (int, float)):
                if sr is None:
                    continue
                k = int(round(float(it) * sr))
                w.writeframes(np.zeros(k, '<i2').tobytes())
                n += k
            else:
                a, s = engine.synth(it['text'], it['lang'])
                if sr is None:
                    sr = s
                    w = wave.open(raw, 'wb')
                    w.setnchannels(1)
                    w.setsampwidth(2)
                    w.setframerate(sr)
                a = _resample(a, s, sr)
                caps.append([round(n / sr / speed, 2), it['text'], it.get('flag', 0)])
                w.writeframes((np.clip(a, -1, 1) * 32767).astype('<i2').tobytes())
                n += len(a)
                done += 1
                if progress:
                    progress(done, len(texts), it['text'])
            k = int(round(pause * sr))
            w.writeframes(np.zeros(k, '<i2').tobytes())
            n += k
        if w is None:
            raise SystemExit('읽을 문장이 하나도 없어요')
        w.close()
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', raw, '-filter:a', atempo_chain(speed),
                        '-ac', '1', '-codec:a', 'libmp3lame', '-b:a', bitrate, out_mp3], check=True)
    return caps, n / sr / speed


def duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)
