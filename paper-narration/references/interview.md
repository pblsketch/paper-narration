# 처음 설정 인터뷰

세 번에 나눠 묻는다. 한 번에 3~4개, 각 질문에 기본값을 붙인다. 사용자가 "기본대로", "알아서"라고 하면 기본값을 쓴다.
답을 받으면 `낭독설정.json`에 저장하고(아래 키), 마지막에 한 줄로 요약해 확인받는다.

## 1회차: 낭독 모델·목소리·속도
1. **어디서 돌릴지 먼저 확인** — `check`를 돌려 GPU가 있는지 본다. 모델 추천이 여기에 달려 있다.
2. **낭독 모델** (기본: Supertonic 3) — `references/models.md`의 표대로 짧게 말한다.
   - Supertonic 3: 31개 언어, 무료 오프라인, 약 380MB, CPU로도 빠름
   - Supertonic 2: 한국어·영어 등 5개 언어, 약 250MB, 가장 빠름
   - Qwen3-TTS: 한국어가 모국어인 목소리(sohee) 포함 9개, Apache-2.0, GPU가 있을 때만 권함 (CPU면 논문 한 편에 몇 시간)
   - 다른 낭독 프로그램: 사용자가 이미 쓰는 명령줄 TTS가 있으면 연결 (command)
   라이선스·네트워크·비용은 models.md대로 사실만 말한다.
3. **목소리 들어 보고 고르기** (기본: Supertonic 3 F1) — 모델마다 목소리가 다르니 꼭 들어 보게 한다.
   - 고를 만한 모델을 내려받고(`setup-model`), 모델마다 `samples --engine <모델>`을 돌린다. 모든 목소리가 같은 문장(한국어 세 문장 + 영어 한 문장)을 읽는다.
   - `samples/index.html`이 모델별로 목소리 이름·설명·재생 버튼을 모은 **고르는 페이지**다. 결과 받는 방법처럼 사용자에게 보여 준다 (Claude면 본인만 보는 페이지로 올리거나, MP3를 첨부).
   - 시간이 걸리는 모델(Qwen3-TTS, CPU에서 목소리 하나에 1분쯤)은 `--voices sohee,serena,ryan`처럼 몇 개만 먼저 만든다.
   - 사용자가 고른 이름을 `engine.name`, `engine.voice`에 넣는다. 영어 문장을 다른 목소리로 읽을지도 물을 수 있다 (기본: 같은 목소리).
4. **속도** (기본: 1.0배, 0.8~2.5) — 플레이어에서도 0.8~2배로 바꿀 수 있으니 보통 1.0을 권한다.
5. **영어 문장** (기본: 영어로 읽기) — 영어 문장은 영어로 읽기 / 건너뛰기.

## 2회차: 거를 내용·장 나누기·학습 장치
6. **읽지 않고 뺄 것** (기본: 모두 뺌, 그림 캡션만 읽음)
   한자 병기 `교사(敎師)` · 본문 인용 `(김철수, 2019)`, `Archer(1995)` · 각주 번호와 쪽 아래 각주 · 표 칸(표 제목은 읽음) · 참고문헌부터 끝 · 영문 초록 · 앞쪽 학술지 정보(DOI, 이메일, 접수일) · 쪽마다 되풀이되는 머리말과 쪽번호 · 그림 캡션
7. **장 나누기** (기본: 장별 파일) — 장별 파일 / 한 파일 / 둘 다(장별 + 전체 이은 파일)
8. **학습 장치** (기본: 켜기) — 장 앞 "미리 생각해 볼 질문", 장 뒤 "이 장의 핵심" 요약과 "떠올려 보기" 퀴즈(질문 → 멈춤 → 정답).
   켜면: 사전 질문 수(기본 1), 요약 문장 수(기본 3), 퀴즈 문항 수(기본 3), 정답 전 멈춤(기본 5초).

## 3회차: 결과 받기·플레이어
9. **결과 받는 방법** (기본: 듣기 페이지)
   - 듣기 페이지: 링크로 여는 플레이어. Claude에서는 본인만 보는 페이지로 올린다 (크기 제한은 delivery.md)
   - MP3 파일: 장별 MP3를 그대로 받기
   - 폴더: 플레이어 폴더를 zip으로 받아 내 컴퓨터 브라우저에서 열기
   - 클라우드 드라이브: 연결된 드라이브 폴더에 올리기 (커넥터가 있을 때)
10. **플레이어 옵션** (듣기 페이지·폴더일 때)
   - 제목 (기본: 논문 낭독 플레이어)
   - 순서: 연도순 / 추가한 순서 (기본: 연도순)
   - 배경음: 브라운 노이즈, 빗소리, 앰비언트 가운데 고를 것 (기본: 셋 다 넣고 재생은 꺼진 상태로 시작) / 없음
   - 장 바뀔 때 알림음 (기본: 켜기), 문장 자막 (기본: 켜기)
11. **작업폴더 위치** — 세션이 바뀌어도 남는 곳. 에이전트가 정해 둔 영구 폴더가 있으면 거기, 없으면 사용자에게 묻는다.

## 저장 형식 (`낭독설정.json`)
빠진 키는 기본값으로 채워진다. 모든 키는 `config.example.json`, 설명은 `scripts/nd_config.py`.

```json
{
  "language": "ko",
  "engine": {"name": "supertonic-3", "model_dir": "~/models/supertonic-3", "voice": "F1", "en_voice": null, "steps": 8},
  // Qwen3-TTS면: "engine": {"name": "qwen3-tts", "voice": "sohee", "qwen_model": "Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", "device": "auto"},
  "reading": {"speed": 1.0, "pause": 0.35, "english": "read"},
  "filters": {"hanja": true, "citations": true, "footnote_marks": true, "footnotes": true, "tables": true,
              "figure_captions": false, "references": true, "english_abstract": true, "front_matter": true, "page_headers": true},
  "chapters": {"split": true, "full_file": false},
  "study": {"enabled": true, "pre_questions": 1, "summary_sentences": 3, "quiz": 3, "answer_wait": 5.0},
  "player": {"title": "논문 낭독 플레이어", "order": "year", "background": ["brown", "rain", "ambient"],
             "chime": true, "captions": true, "bitrate": "32k"},
  "delivery": "player-page"
}
```
`engine.name`을 바꾸면 `engine.model_dir`도 맞춰 바꾼다 (예: `~/models/supertonic-2`). 실제 파일에는 `//` 줄을 넣지 않는다 (JSON은 주석을 받지 않음).

## 확인 문장 예
"Supertonic 3 여성 F1, 1배속, 참고문헌·표·각주·인용 표시는 빼고, 장별 파일에 학습 장치(질문 1, 요약 3문장, 퀴즈 3문항)를 붙여 연도순 듣기 페이지로 드릴게요. 이대로 할까요?"
