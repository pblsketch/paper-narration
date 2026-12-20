# 논문 낭독 스킬 (paper-narration)

논문·보고서 PDF를 **장별 낭독 MP3**로 만들고, 장마다 **사전 질문·핵심 요약·떠올려 보기 퀴즈**(학습 장치)와 **문장 자막**이 붙은 **듣기 페이지**로 묶어 주는 에이전트 스킬입니다. 처음 쓸 때 인터뷰로 낭독 모델·목소리·속도·빼고 읽을 내용·학습 장치·배경음·결과 받는 방법을 맞춥니다.

## 낭독 모델
| 모델 | 한국어 목소리 | 라이선스 | 이 스킬을 만든 4코어 CPU에서 |
|---|---|---|---|
| Supertonic 3 (기본) | 여성 5, 남성 5 | OpenRAIL-M | 낭독 1분에 약 11~16초 |
| Supertonic 2 | 여성 5, 남성 5 | OpenRAIL-M | 낭독 1분에 약 7초 |
| Qwen3-TTS CustomVoice | sohee(한국어 모국어) 등 9개 | Apache-2.0 | 낭독 1분에 3분 넘게 (GPU 권장) |

처음 쓸 때 모델마다 모든 목소리로 같은 문장을 읽은 맛보기 페이지를 만들어 들어 보고 고릅니다. 조사한 다른 모델과 넣지 않은 이유: [`paper-narration/references/models.md`](paper-narration/references/models.md)

## 설치
- **Claude(claude.ai, Claude 앱)**: `paper-narration` 폴더를 zip으로 묶어(zip 안 맨 위 폴더 이름이 `paper-narration`이어야 함) 사이드바 Plugins → Add → Upload plugin으로 올립니다. [Releases](../../releases)에 `paper-narration.zip`이 있으면 그걸 받아 써도 됩니다. GitHub의 Code → Download ZIP은 폴더가 한 겹 더 감싸져 있으니 풀어서 `paper-narration` 폴더만 다시 묶으세요. 설정에서 코드 실행("Code execution and file creation")이 켜져 있어야 합니다.
- **Claude Code**: `paper-narration/` 폴더를 `~/.claude/skills/`에 둡니다.
- **OpenAI dots, Meta Muse**: 사용자가 스킬을 설치하는 공식 방법은 확인하지 못했지만 둘 다 자기 리눅스 환경에서 코드를 돌릴 수 있다고 알려져 있습니다. zip을 주고 "풀어서 SKILL.md대로 해 줘, 먼저 check를 돌려 줘"라고 부탁해 보세요.
- **Pickle**: 브라우저·전화 에이전트라 이 스킬을 돌린 근거를 찾지 못했습니다.
- 조사 내용과 출처: [`paper-narration/references/agents.md`](paper-narration/references/agents.md)

자세한 사용 안내: [`paper-narration/README.md`](paper-narration/README.md)

## 출처와 감사
이 스킬은 성균관대학교 국어국문학과 노대원 교수님이 만든 **글숨**(학술 논문 특화 무료 음성 리더, 안드로이드 앱과 웹)을 참고해 만들었습니다. 논문을 소리 내어 읽어 주는 방식, 한자 병기·본문 인용·각주를 걸러 읽는 방식, 0.8~2.5배 속도 범위를 글숨에서 착안했습니다. 이 스킬의 코드는 새로 작성했으며 글숨의 코드는 들어 있지 않습니다.
- 글숨 소개: https://daewonnoh.github.io/geulsum/
- 글숨 Web: https://daewonnoh.github.io/geulsum/web/
- 글숨 저장소: https://github.com/daewonnoh/geulsum

## 라이선스와 포함하지 않은 것
- 낭독 모델 가중치는 저장소에 넣지 않았습니다. 처음 쓸 때 `setup-model` 명령이 Hugging Face 공식 저장소(Supertone/supertonic-3, supertonic-2, Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice)에서 내려받습니다. Supertonic은 OpenRAIL-M(금지된 쓰임새 목록 있음), Qwen3-TTS는 Apache-2.0입니다.
- `paper-narration/scripts/supertonic_helper.py`는 Supertone 공식 예제 코드이며 MIT 라이선스입니다 (`paper-narration/scripts/LICENSE-supertonic-code-MIT.txt`).
- 배경음과 알림음(`paper-narration/assets/*.mp3`)은 코드로 만든 소리입니다.
