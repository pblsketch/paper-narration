# 논문 낭독 스킬 (paper-narration) 사용 안내

논문·보고서 PDF를 장별 낭독 MP3로 만들고, 장마다 질문·요약·퀴즈(학습 장치)와 문장 자막이 붙은 듣기 페이지로 묶어 주는 에이전트 스킬입니다.

## 무엇을 해 주나요
- PDF에서 본문만 뽑아 장별로 나눕니다. 참고문헌, 영문 초록, 표 칸, 각주, 본문 인용 표시, 한자 병기, 쪽 머리말은 빼고 읽습니다(인터뷰에서 바꿀 수 있어요).
- 낭독 모델을 고릅니다. Supertonic 3·2는 무료 오프라인 모델로 CPU에서도 빠르고, Qwen3-TTS는 한국어가 모국어인 목소리(sohee)가 있지만 GPU가 있어야 쓸 만합니다. 모델마다 모든 목소리로 같은 문장을 읽은 맛보기를 듣고 고릅니다.
- 장 앞에 "미리 생각해 볼 질문", 장 뒤에 "이 장의 핵심"과 "떠올려 보기" 퀴즈를 붙입니다. 퀴즈마다 원문 근거를 검사합니다.
- 듣기 페이지: 여러 논문을 연도순으로 이어 듣기, 이어 듣기 기억, 배속, 잠금 화면 조작, 배경음(브라운 노이즈·빗소리·앰비언트), 장 알림음, 지금 읽는 문장 자막(누르면 그 문장부터 재생).

## 설치
- **Claude(claude.ai, Claude 앱)**: 사이드바 Plugins → Add → Upload plugin → `paper-narration.zip`. 설정에서 코드 실행("Code execution and file creation")이 켜져 있어야 합니다.
- **Claude Duet**: Claude 계정에 올린 스킬을 이어받는다고 알려져 있습니다. 같은 zip을 계정에 올리면 됩니다.
- **Claude Code**: `~/.claude/skills/paper-narration/`에 폴더째 둡니다.
- **OpenAI dots**: dot마다 자기 클라우드 컴퓨터가 있어 코드를 돌릴 수 있습니다. 스킬 업로드는 ChatGPT의 일부 요금제에만 문서화돼 있어, zip을 대화에 첨부하고 "풀어서 SKILL.md대로 해 줘"라고 부탁하는 방법을 권합니다(문서로 확인 못 한 추정).
- **Meta Muse**: 사용자가 스킬을 설치하는 방법은 없지만(Meta가 만든 스킬만), 전용 Ubuntu 가상 머신에서 코드를 돌린다고 알려져 있습니다. zip이나 SKILL.md를 주고 실행을 부탁해 보세요. 모델 내려받기는 Muse의 승인 단계를 거칠 수 있어요.
- **Pickle**: 브라우저와 전화로 일하는 에이전트라 이 스킬을 돌린 근거를 찾지 못했습니다. 다른 곳에서 만든 결과를 건네 쓰세요.
- 자세한 조사 결과와 출처: `references/agents.md`

## 처음 쓸 때
"이 논문 낭독해 줘"라고 하면 에이전트가 먼저 세 번에 나눠 묻습니다.
1. 낭독 모델, 목소리(모델별 맛보기 페이지로 들어 보고 고름), 속도, 영어 문장 처리
2. 읽지 않을 것, 장 나누기, 학습 장치
3. 결과 받는 방법(듣기 페이지·MP3·폴더·드라이브), 플레이어 제목·순서·배경음
답은 작업폴더의 `낭독설정.json`에 저장되고, 다음부터는 묻지 않습니다. "낭독 설정 바꿔 줘"로 고칠 수 있어요.

## 필요한 것
- 파이썬 3, ffmpeg, (PDF일 때) pdftotext, 그리고 Supertonic이면 numpy·onnxruntime, Qwen3-TTS면 qwen-tts(PyTorch 포함)
- 모델 내려받기용 접속 허용: `huggingface.co`, `*.hf.co`(예: `us.aws.cdn.hf.co`)
- 디스크: 모델 약 380MB(Supertonic 3), 약 250MB(Supertonic 2), 약 2.4GB(Qwen3-TTS 0.6B)와 PyTorch

## 출처와 감사
이 스킬은 성균관대학교 국어국문학과 노대원 교수님이 만든 **글숨**(학술 논문 특화 무료 음성 리더, 안드로이드 앱과 웹)을 참고해 만들었습니다. 논문을 소리 내어 읽어 주는 방식, 한자 병기·본문 인용·각주를 걸러 읽는 방식, 0.8~2.5배 속도 범위를 글숨에서 착안했습니다. 이 스킬의 코드는 새로 작성했으며 글숨의 코드는 들어 있지 않습니다.
- 글숨 소개: https://daewonnoh.github.io/geulsum/
- 글숨 Web: https://daewonnoh.github.io/geulsum/web/
- 글숨 저장소: https://github.com/daewonnoh/geulsum

## 알아 둘 것
- 낭독 속도(4코어 클라우드 CPU): Supertonic은 1시간 30분짜리 논문이 15~25분, Qwen3-TTS는 CPU에서 5시간 가까이 걸립니다.
- Claude 페이지로 올릴 때: 한 버전에 모두 256MiB, 파일 하나 32MiB까지. 32k 음성 기준으로 한 페이지에 약 15~17시간 분량이 들어갑니다. 넘으면 플레이어를 나눕니다.
- 라이선스: Supertonic 모델은 OpenRAIL-M(금지된 쓰임새 목록 있음), Qwen3-TTS는 Apache-2.0입니다. 비교 조사는 `references/models.md`. 포함된 `supertonic_helper.py`는 Supertone 공식 예제 코드(MIT, `scripts/LICENSE-supertonic-code-MIT.txt`).
- 저작권이 있는 논문의 낭독 파일은 개인 공부용으로 쓰세요.
- PDF 구조가 특이하면 장이 잘못 나뉘거나 군더더기가 남을 수 있어요. 에이전트가 낭독 전에 장 목록과 첫 문장을 보여 주니 그때 확인하면 됩니다.
