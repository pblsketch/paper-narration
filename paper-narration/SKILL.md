---
name: paper-narration
description: 논문·보고서·긴 글(PDF, 텍스트)을 장별 낭독 MP3로 만들고, 장마다 사전 질문·핵심 요약·떠올려 보기 퀴즈(학습 장치)와 문장 자막이 붙은 듣기 페이지(플레이어)로 묶는다. 처음 쓸 때 인터뷰로 낭독 모델·목소리·속도·거를 내용·학습 장치·배경음·결과 받는 방법을 맞춘다. 낭독 모델은 Supertonic 3·2(CPU로도 빠름)와 Qwen3-TTS(GPU 권장, 한국어 목소리 포함)에서 고르고, 목소리는 맛보기를 들어 보고 고른다. "논문 읽어 줘", "이 PDF 낭독 파일로", "논문 오디오북", "들으면서 공부하게" 같은 요청에 쓴다. Turns papers into chapter-by-chapter narrated audio with study prompts and a caption player.
---

# 논문 낭독 스킬

글을 **장별 낭독 MP3 → (선택) 학습 장치 음성 → 듣기 페이지**로 만든다. 모든 일은 `scripts/nangdok.py` 한 도구로 한다.

```
S=<이 스킬 폴더>/scripts
python3 $S/nangdok.py --work <작업폴더> <명령> ...
```
작업폴더에 설정(`낭독설정.json`), 목록(`library.json`), 논문별 원고·음성·자막(`papers/<id>/`), 플레이어(`player/`)가 쌓인다.
**작업폴더는 세션이 바뀌어도 남는 곳에 둔다** (클라우드 에이전트라면 영구 저장 폴더. 모르면 사용자에게 묻는다). 모델 폴더는 새 환경마다 다시 받아도 된다.

## 0. 처음 쓸 때: 인터뷰로 설정 만들기
작업폴더에 `낭독설정.json`이 없으면 낭독 전에 인터뷰를 한다. 질문, 기본값, 설정 키는 `references/interview.md`에 있다.
- 세 번에 나눠 묻는다: ① 낭독 모델·목소리·속도 ② 거를 내용·장 나누기·학습 장치 ③ 결과 받는 방법·플레이어.
  매번 기본값을 함께 보여 주고 "기본대로"라고 하면 그대로 쓴다.
- **목소리는 반드시 들어 보고 고르게 한다.** 고를 만한 모델마다 `setup-model` 뒤 `samples --engine <모델>`을 돌리면 같은 문장을 모든 목소리로 읽은 MP3와 고르는 페이지 `samples/index.html`이 생긴다. 이 페이지(또는 MP3)를 보여 주고 이름을 고르게 한다.
- 모델 선택지와 라이선스·네트워크·비용은 `references/models.md`를 보고 사실대로 말한다. 모르는 것은 모른다고 한다.
- 답을 `낭독설정.json`으로 저장하고(빠진 키는 기본값), 한 줄 요약으로 확인받는다. 나중에 "설정 바꿔 줘"라고 하면 그 부분만 다시 묻는다.
- 사용자의 이름·계정·폴더 id 같은 개인 정보는 설정에 넣지 않는다.

## 1. 준비물 확인
```
python3 $S/nangdok.py check          # 파이썬 패키지, ffmpeg, pdftotext, 모델, (Qwen3-TTS면) GPU
python3 $S/nangdok.py setup-model    # 모델 내려받기 (Supertonic 3 약 380MB, 2 약 250MB, Qwen3-TTS 0.6B 약 2.4GB)
python3 $S/nangdok.py samples [--engine qwen3-tts] [--voices sohee,ryan]   # 목소리 맛보기 + 고르는 페이지
```
- 빠진 파이썬 패키지는 check가 알려 주는 대로 설치한다 (Supertonic: `numpy onnxruntime`, Qwen3-TTS: `qwen-tts soundfile`, PyTorch 포함 수 GB). ffmpeg·pdftotext(poppler-utils)가 없으면 사용자에게 설치가 필요하다고 알린다.
- 모델은 `huggingface.co`와 큰 파일 서버 `*.hf.co`(예: `us.aws.cdn.hf.co`)에서 받는다. Qwen3-TTS 패키지는 PyPI에서 받는다. 막히면(403 등) 막힌 호스트 이름을 그대로 알리고 허용을 부탁한다. 다른 사이트·사본·미러로 돌아가지 않는다.

## 2. 글 준비 (낭독 전에 꼭 확인)
```
python3 $S/nangdok.py prepare 논문.pdf --id kim2023-agency --title "김OO(2023), 「제목」, 『학술지』 12(3)" --short "김OO(2023) 짧은 제목" --year 2023
```
- PDF에서 본문을 뽑고, 설정대로 머리말·쪽번호·각주·표 칸·참고문헌·영문 초록·앞쪽 학술지 정보를 빼고, 'Ⅰ.', '1장' 같은 장 제목에서 나눈다. 0번은 첫 장 앞(제목·요약).
- 결과(장 목록, 글자 수, 예상 길이, 뺀 부분, 첫 문장)를 사용자에게 짧게 보여 주고 확인받는다. 긴 글은 낭독 시간이 오래 걸린다고 미리 말한다.
- 장이 이상하게 나뉘면 `--pattern '정규식'`으로 다시 하거나, `papers/<id>/chapters/NN.txt`를 직접 고친다(첫 줄이 장 제목). 0번에 저자 소속·학술지명 같은 군더더기가 남으면 지워도 된다.
- 제목·저자·연도는 PDF 첫 쪽에서 확인한 대로 쓴다. 짐작해서 채우지 않는다.
- 텍스트(.txt, .md)도 같은 명령으로 받는다. 워드·한글 파일은 먼저 텍스트로 바꾼다.

## 3. 낭독
```
python3 $S/nangdok.py narrate --id kim2023-agency            # 모든 장 (이미 만든 장은 건너뜀)
python3 $S/nangdok.py narrate --id kim2023-agency --chapters 1,2
```
- 장마다 `audio/NN.mp3`와 자막 `captions/NN.json`(문장별 시작 시각)을 만든다. 시각은 실제로 이어 붙인 길이로 계산해 정확하다.
- 속도 참고(이 스킬을 만든 4코어 클라우드 CPU 기준): Supertonic은 낭독 1분에 7~16초, 논문 한 편(1~2시간 분량)에 15~30분. Qwen3-TTS는 CPU에서 낭독 1분에 3분 넘게 걸려 GPU가 없으면 권하지 않는다. 오래 걸리면 백그라운드로 돌리고, 끝나면 알린다.
- 중간에 끊겨도 다시 실행하면 남은 장부터 이어 한다.

## 4. 학습 장치 (설정 study.enabled가 true일 때)
1. 장마다(0번 제목·요약 제외) 사전 질문, 핵심 요약, 퀴즈를 **그 장 원고만 보고** 써서 `papers/<id>/study.json`에 저장한다. 형식과 쓰는 법은 `references/study-guide.md`.
2. `python3 $S/nangdok.py check-study --id <id>` — 개수와, 퀴즈 근거(evidence)가 원고에 글자 그대로 있는지 검사한다. 통과할 때까지 고친다.
3. `python3 $S/nangdok.py study-audio --id <id>` — 장 앞 질문 음성(`NN_pre.mp3`), 장 뒤 요약·퀴즈 음성(`NN_post.mp3`)과 자막.

## 5. 결과 전달 (설정 delivery)
```
python3 $S/nangdok.py build-player                 # 모든 글 → <작업폴더>/player/
python3 $S/nangdok.py build-player --include a,b  # 일부만 (용량 나누기)
python3 $S/nangdok.py status
```
- 플레이어: 연도순(또는 추가순) 플레이리스트, 끝나면 다음 장·다음 글로 이어 재생, 이어 듣기, 배속, 15초 이동, 잠금 화면 조작, 학습 장치 켜기/끄기, 배경음, 장 알림음, 문장 자막(누르면 그 문장부터 재생, 퀴즈 정답은 들리기 전까지 흐리게).
- 전달 방법별 할 일, Claude 페이지 크기 제한(버전 하나 모두 256MiB, 파일 하나 32MiB), 새 글을 같은 페이지에 더하는 법은 `references/delivery.md`.
- 전달할 때 뺀 부분(참고문헌, 표 칸 등)과 걸린 시간을 한두 줄로 알린다.

## 지킬 것
- 원고에 없는 내용을 지어내지 않는다. 학습 장치도 그 장 원고에서만 만든다.
- 사용자가 따로 말하지 않으면 결과를 공개 게시하거나 남에게 보내지 않는다. 페이지는 본인만 보는 상태로 만든다.
- 저작권이 있는 글은 사용자 개인 공부용으로 만든다. 남과 나눌지는 사용자가 정한다고 한 번 알린다.
- 모델 라이선스(OpenRAIL-M)에 금지된 쓰임새가 있다. 처음 설정할 때 한 번 알린다.
- 실패하면 막힌 단계와 오류를 그대로 알리고, 다른 우회로를 찾지 않는다.

## 출처
성균관대학교 국어국문학과 노대원 교수님의 글숨(https://daewonnoh.github.io/geulsum/ , 글숨 Web https://daewonnoh.github.io/geulsum/web/ , 저장소 https://github.com/daewonnoh/geulsum)을 참고해 만든 스킬이다. 사용자에게 이 스킬을 소개하거나 결과를 공유할 때 이 출처를 함께 밝힌다.

## 파일
- `scripts/nangdok.py` 명령 도구 · `nd_text.py` 본문 뽑기·거르기·장 나누기 · `nd_audio.py` 낭독 엔진(Supertonic, Qwen3-TTS, command)·이어 붙이기 · `nd_config.py` 설정 기본값과 검사 · `supertonic_helper.py` Supertone 공식 예제 코드(MIT)
- `assets/player.tpl.html` 플레이어 틀 · `assets/bg-*.mp3`, `chime.mp3` 배경음·알림음(코드로 만든 소리)
- `config.example.json` 설정 예시(모든 키와 기본값)
- `references/` interview.md, models.md, study-guide.md, delivery.md, agents.md(에이전트별 설치)
