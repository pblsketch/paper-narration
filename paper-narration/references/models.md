# 낭독 모델 선택지

인터뷰에서 이 표대로 사실만 말한다. 조사·시험 날짜: 2026-12-19~20. 속도는 이 스킬을 만든 클라우드 CPU(4코어)에서 같은 한국어 문장으로 잰 값이다 (컴퓨터마다 다르다).

## 이 스킬에 들어 있는 것 (직접 시험함)
| 모델 `engine.name` | 언어 | 목소리 | 라이선스 | 필요한 것 | CPU 속도 (낭독 1분 만드는 데) | 받는 크기 |
|---|---|---|---|---|---|---|
| **Supertonic 3** `supertonic-3` (기본) | 31개 (ko, en, ja 등. 중국어는 없음*) | 여성 F1~F5, 남성 M1~M5 | 모델 OpenRAIL-M, 예제 코드 MIT | numpy, onnxruntime, ffmpeg | 약 11~16초 | 약 380MB |
| **Supertonic 2** `supertonic-2` | ko, en, es, pt, fr | 여성 F1~F5, 남성 M1~M5 | 모델 OpenRAIL-M, 예제 코드 MIT | 같음 | 약 7초 | 약 250MB |
| **Qwen3-TTS CustomVoice** `qwen3-tts` | 10개 (ko, en, zh, ja, de, fr, ru, pt, es, it) | 9개: **sohee(한국어 여성)**, vivian·serena(중국어 여성), uncle_fu·dylan·eric(중국어 남성), ryan·aiden(영어 남성), ono_anna(일본어 여성) | Apache-2.0 | `pip install qwen-tts soundfile` (PyTorch 포함, 수 GB), **GPU 권장** | 약 3분 20초 (낭독 길이의 3배 넘게 걸림) | 0.6B 약 2.4GB (1.7B도 있음) |
| 다른 명령줄 TTS `command` | 프로그램에 따라 | 프로그램에 따라 | 프로그램에 따라 | — | — | — |

\* Supertonic 3 지원 언어(모델 카드 기준): en, ko, ja, ar, bg, cs, da, de, el, es, et, fi, fr, hi, hr, hu, id, it, lt, lv, nl, pl, pt, ro, ru, sk, sl, sv, tr, uk, vi.

### 고르는 기준 (사용자에게 이렇게 말한다)
- **GPU가 없는 환경(대부분의 클라우드 에이전트, 노트북)**: Supertonic 3이나 2. 논문 한 편(1시간 30분 분량)을 15~25분에 만든다.
- **GPU가 있는 컴퓨터**: Qwen3-TTS도 고를 만하다. 한국어가 모국어인 목소리(sohee)가 있다. CPU에서는 같은 논문에 5시간 가까이 걸리니 권하지 않는다.
- 목소리 품질은 사람마다 다르게 느낀다. **반드시 `samples`로 맛보기를 들려주고 고르게 한다** (interview.md).
- Qwen3-TTS는 다른 나라 말이 모국어인 목소리도 한국어를 읽지만, 억양이 다를 수 있다. 그것도 맛보기로 확인한다.
- Qwen3-TTS는 문장마다 생성 결과가 조금씩 달라질 수 있는 방식(자기회귀 생성)이다. 긴 글에서 드물게 낱말을 빼거나 되풀이할 수 있으니, 처음엔 한 장만 만들어 들어 보게 한다.

### 라이선스·네트워크
- OpenRAIL-M(Supertonic)은 넓게 쓸 수 있지만 **금지된 쓰임새 목록**이 있다 (모델 폴더의 `LICENSE`). 처음 설정할 때 한 번 알린다.
- 내려받는 곳: Supertonic은 `huggingface.co`와 `*.hf.co`. Qwen3-TTS는 PyPI(`pypi.org`, `files.pythonhosted.org`)와 Hugging Face. Hugging Face의 새 내려받기 방식(Xet, `cas-server.xethub.hf.co`)이 막힌 환경이면 `HF_HUB_DISABLE_XET=1`을 주면 일반 방식으로 받는다 (setup-model이 자동으로 줌).
- Supertonic 3 모델 카드는 웃음 같은 표현 태그(`<laugh>` 등)를 지원한다고 적고 있다. 그래서 원고의 `<표 1>` 같은 꺾쇠는 낭독 전에 벗겨 `표 1`로 바꾼다 (nd_text.clean).
- 출처: https://huggingface.co/Supertone/supertonic-3 , https://huggingface.co/Supertone/supertonic-2 , https://github.com/supertone-inc/supertonic , https://huggingface.co/Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice

## 조사했지만 넣지 않은 것
| 모델 | 한국어 | 라이선스 | 넣지 않은 이유 | 출처 |
|---|---|---|---|---|
| Chatterbox Multilingual (Resemble AI) | 있음 (23개 언어) | MIT | 직접 시험: CPU에서 낭독 길이의 약 5배 시간. 목소리를 고르는 방식이 아니라 남의 목소리 녹음을 복제하는 방식이고, 출력에 워터마크가 들어감 | https://www.resemble.ai/learn/models/chatterbox-multilingual |
| MeloTTS 한국어 (MyShell) | 있음 (KR 목소리 1개) | MIT | CPU 실시간이라고 소개됨. 공식 설치가 GitHub 소스 설치라 이 환경에서 시험하지 못함. 같은 이름의 PyPI 패키지는 게시자 정보가 없어 쓰지 않음 | https://huggingface.co/myshell-ai/MeloTTS-Korean |
| MMS-TTS kor (Meta) | 있음 | CC-BY-NC 4.0 (비상업) | 비상업 라이선스 | https://github.com/HeeJayC/Awesome-Korean-TTS-Local- |
| Fun-CosyVoice3-0.5B | 있음 | Apache-2.0 | GPU 중심, 시험하지 못함 | 같은 목록 |
| GPT-SoVITS, 제로샷 TTS류 | 있음 | MIT | 목소리 복제 방식 | 같은 목록 |
| XTTS-v2, F5-TTS, Fish Audio S2 | 일부만 | 비상업 또는 연구용 | 라이선스 | https://www.yaps.ai/blog/best-local-tts-models |
| Kokoro, Piper, Pocket TTS 등 | 한국어 확인 안 됨 | — | 한국어 지원을 확인하지 못함 | 같은 글 |
| OpenAI 음성 API | 있음 | 유료 API | API 문서에 올라 있는 모델 `tts-1`, `tts-1-hd`, `gpt-4o-mini-tts` 등이 모두 2027-01-06 종료 예정(2026-12-19 확인) | https://developers.openai.com/api/reference/resources/audio/subresources/speech/methods/create |
| Microsoft Edge 낭독(edge-tts류) | 있음 | 공식 공개 API 아님 | 약관을 확인하지 못했고, 이 환경에서 접속(`speech.platform.bing.com`)이 막혀 시험하지 못함 | — |

목소리를 복제하는 모델은 사용자가 본인 목소리나 허락받은 목소리로 쓰겠다고 할 때만 `command`로 연결하는 것을 돕는다.

## 다른 낭독 프로그램 연결 (`command`)
설정 예:
```json
"engine": {"name": "command", "voice": "목소리이름",
           "command": "my-tts --lang {lang} --voice {voice} --in {text_file} --out {out_wav}"}
```
- 명령은 `{text_file}`(UTF-8 글 한 문장)을 읽어 `{out_wav}`에 음성을 저장해야 한다. WAV가 아니면 ffmpeg로 바꿔 읽는다.
- `{lang}`은 `ko` 또는 `en`, `{voice}`는 설정의 voice.
- 유료 API를 쓰려면 그 서비스의 공식 문서대로 문장 하나를 WAV로 저장하는 작은 스크립트를 만들어 넣는다. API 키는 환경변수로 두고 설정 파일에 적지 않는다.
- command로 연결한 서비스의 라이선스·약관·가격은 이 스킬이 확인해 주지 않는다. 사용자가 직접 확인해야 한다고 말한다.
