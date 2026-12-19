#!/usr/bin/env python3
"""논문 낭독 스킬 명령 모음.

  python3 nangdok.py check                         준비물 확인
  python3 nangdok.py setup-model                   낭독 모델 내려받기 (Supertonic)
  python3 nangdok.py samples [--voices F1,M1]      목소리 맛보기 MP3
  python3 nangdok.py prepare 글.pdf --id ID --title "..." [--short ..] [--year 2023]
                                                   본문 뽑기·거르기·장 나누기 (낭독 전 확인용)
  python3 nangdok.py narrate --id ID               장별 낭독 MP3 + 자막
  python3 nangdok.py check-study --id ID           학습 장치 원고(study.json) 검사
  python3 nangdok.py study-audio --id ID           학습 장치 음성 + 자막
  python3 nangdok.py build-player [--include a,b]  듣기 페이지(플레이어) 폴더 만들기
  python3 nangdok.py status                        지금까지 만든 것

공통 옵션: --work 작업폴더 (기본: 환경변수 NANGDOK_WORK 또는 ./nangdok-work)
          --config 설정파일 (기본: 작업폴더/낭독설정.json)
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import nd_config  # noqa: E402
import nd_text  # noqa: E402

PHRASES = {
    'ko': {'pre_intro': '미리 생각해 볼 질문입니다.', 'ordinal': ['첫째', '둘째', '셋째', '넷째'],
           'pre_outro': '이 질문을 떠올리며 들어 보세요.', 'sum_intro': '이 장의 핵심입니다.',
           'quiz_intro': '이제 떠올려 보기입니다. 질문을 듣고, 잠시 답을 떠올려 보세요.',
           'quiz_n': ['첫 번째 질문.', '두 번째 질문.', '세 번째 질문.', '네 번째 질문.', '다섯 번째 질문.'],
           'answer': '정답.'},
    'en': {'pre_intro': 'A question to think about first.', 'ordinal': ['First,', 'Second,', 'Third,', 'Fourth,'],
           'pre_outro': 'Keep this in mind as you listen.', 'sum_intro': 'The key points of this chapter.',
           'quiz_intro': 'Now, a recall check. Listen to each question and try to answer it.',
           'quiz_n': ['Question one.', 'Question two.', 'Question three.', 'Question four.', 'Question five.'],
           'answer': 'Answer.'},
}


# ---------------------------------------------------------------- 공통
def paths(a):
    work = os.path.abspath(os.path.expanduser(a.work or os.environ.get('NANGDOK_WORK') or 'nangdok-work'))
    cfgp = a.config or os.path.join(work, '낭독설정.json')
    return work, cfgp


def lib_load(work):
    p = os.path.join(work, 'library.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {'papers': []}


def lib_save(work, lib):
    p = os.path.join(work, 'library.json')
    tmp = p + '.tmp'
    json.dump(lib, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def lib_paper(lib, pid):
    for p in lib['papers']:
        if p['id'] == pid:
            return p
    raise SystemExit(f'없는 id예요: {pid}  (status로 목록을 보세요)')


def safe_id(s):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', s):
        raise SystemExit('id는 영문·숫자·-·_ 로 64자 이내로 지어 주세요 (예: kim2023-agency)')
    return s


def fmt(sec):
    sec = int(sec)
    return f'{sec // 3600}시간 {sec % 3600 // 60}분' if sec >= 3600 else f'{sec // 60}분 {sec % 60}초'


# ---------------------------------------------------------------- check / setup-model / samples
def cmd_check(a):
    work, cfgp = paths(a)
    cfg = nd_config.load(cfgp)
    ok = True
    print(f'작업폴더: {work}')
    print(f'설정파일: {cfgp} ' + ('(있음)' if os.path.exists(cfgp) else '(없음 → 인터뷰로 만드세요. 지금은 기본값으로 봅니다)'))
    en = cfg['engine']['name']
    mods = ('numpy', 'onnxruntime') if en.startswith('supertonic') else ('numpy', 'torch', 'qwen_tts') \
        if en == 'qwen3-tts' else ('numpy',)
    for mod in mods:
        has = importlib.util.find_spec(mod) is not None
        need = True
        pipname = {'qwen_tts': 'qwen-tts soundfile'}.get(mod, mod)
        print(f"  {'✓' if has else '✗'} 파이썬 {mod}" + ('' if has else f'  → pip install {pipname}'))
        ok &= has or not need
    for tool, why in (('ffmpeg', '음성 잇기·MP3 만들기'), ('ffprobe', '길이 재기'), ('pdftotext', 'PDF 본문 뽑기 (poppler-utils)')):
        has = shutil.which(tool) is not None
        print(f"  {'✓' if has else '✗'} {tool} ({why})")
        ok &= has or tool == 'pdftotext'
    e = cfg['engine']
    if e['name'].startswith('supertonic'):
        md = nd_config.model_dir(cfg)
        has = os.path.exists(os.path.join(md, 'onnx', 'vocoder.onnx'))
        print(f"  {'✓' if has else '✗'} 모델 {e['name']} ({md})" + ('' if has else '  → setup-model'))
    elif e['name'] == 'qwen3-tts':
        if importlib.util.find_spec('torch'):
            import torch
            print('  · GPU:', '있음 (빠름)' if torch.cuda.is_available() else '없음 → CPU로 돌면 낭독 길이의 3~4배 시간이 걸려요')
        print(f"  · 모델 {e['qwen_model']} (setup-model로 미리 받거나 첫 낭독 때 받음)")
    else:
        print(f"  · 명령 엔진: {e['command']}")
    print('준비됨' if ok else '빠진 것을 먼저 갖춰 주세요')
    return 0 if ok else 1


def cmd_setup_model(a):
    work, cfgp = paths(a)
    cfg = nd_config.load(cfgp)
    name = cfg['engine']['name']
    if name == 'qwen3-tts':
        os.environ.setdefault('HF_HUB_DISABLE_XET', '1')
        from huggingface_hub import snapshot_download
        t0 = time.time()
        p = snapshot_download(cfg['engine']['qwen_model'])
        print(f'모델 준비됨: {p} ({time.time() - t0:.0f}초)')
        print('라이선스: Apache-2.0 (모델 카드 확인)')
        return 0
    if not name.startswith('supertonic'):
        print('명령 엔진은 내려받을 모델이 없어요.')
        return 0
    import nd_audio
    md = nd_config.model_dir(cfg)
    base = f'https://huggingface.co/{nd_audio.SUPERTONIC_REPOS[name]}/resolve/main'
    t0 = time.time()
    for f in nd_audio.MODEL_FILES:
        dst = os.path.join(md, f)
        if os.path.exists(dst) and os.path.getsize(dst) > 0:
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        r = subprocess.run(['curl', '-sSfL', '--retry', '3', '-o', dst + '.part', f'{base}/{f}'],
                           capture_output=True, text=True)
        if r.returncode:
            print(f'내려받기 실패: {f}\n{r.stderr.strip()}')
            print('huggingface.co 와 *.hf.co (큰 파일 서버, 예: us.aws.cdn.hf.co) 접속이 허용돼 있는지 확인하세요.')
            return 1
        os.replace(dst + '.part', dst)
        print('  받음', f, flush=True)
    print(f'모델 준비됨: {md} ({time.time() - t0:.0f}초)')
    print('라이선스: OpenRAIL-M (금지된 쓰임새 목록이 있어요) →', os.path.join(md, 'LICENSE'))
    return 0


def cmd_samples(a):
    """설정의 엔진으로 목소리 맛보기 MP3를 만들고, samples/index.html(들어 보고 고르는 페이지)을 다시 만든다.
    다른 엔진도 들어 보려면 --engine 으로 바꿔 여러 번 실행한다 (모델이 있어야 함)."""
    work, cfgp = paths(a)
    cfg = nd_config.load(cfgp)
    import nd_audio
    if a.engine:
        cfg['engine']['name'] = a.engine
        if a.engine.startswith("supertonic"):
            cfg['engine']['model_dir'] = f'~/models/{a.engine}'
    en = cfg['engine']['name']
    out = os.path.join(work, 'samples')
    os.makedirs(out, exist_ok=True)
    text = a.text or SAMPLE_TEXT.get(cfg['language'], SAMPLE_TEXT['ko'])
    allv = nd_config.voices_for(en)
    voices = allv if (not a.voices or a.voices == 'all') else a.voices.split(',')
    if en == 'command':
        voices = [cfg['engine'].get('voice') or 'default']
    eng = None
    for v in voices:
        c = json.loads(json.dumps(cfg))
        c['engine']['voice'] = v
        c['engine']['en_voice'] = v
        nd_config.validate(c)
        if eng is None or en == 'command':
            eng = nd_audio.make_engine(c)
        else:
            eng = _revoice(eng, c)
        items = [{'text': s['text'], 'lang': s['lang'], 'flag': 0}
                 for s in nd_text.sentences(nd_text.clean(text, cfg['filters']), cfg['language'])]
        dst = os.path.join(out, f"{en}--{v}.mp3")
        t0 = time.time()
        _, d = nd_audio.render(eng, items, dst, 1.0, cfg['reading']['pause'])
        print(f'{dst}  ({d:.0f}초 음성, 만드는 데 {time.time() - t0:.0f}초)', flush=True)
    page = _samples_page(out, text)
    print('들어 보고 고르는 페이지:', page)
    return 0


SAMPLE_TEXT = {
    'ko': '안녕하세요. 이 목소리로 논문을 읽어 드릴게요. 교사의 전문성은 혼자가 아니라 동료와의 관계 속에서 자랍니다. '
          'Relational agency emerges between people, not inside one person.',
    'en': 'Hello. This is how I will read your papers. Relational agency emerges between people, not inside one person.',
}
VOICE_NOTES = {
    'supertonic-3': {'F': '여성', 'M': '남성'}, 'supertonic-2': {'F': '여성', 'M': '남성'},
    'qwen3-tts': {'sohee': '여성, 한국어가 모국어인 목소리', 'vivian': '여성, 중국어 목소리', 'serena': '여성, 중국어 목소리',
                  'uncle_fu': '남성, 중국어 목소리', 'dylan': '남성, 중국어(베이징) 목소리', 'eric': '남성, 중국어(쓰촨) 목소리',
                  'ryan': '남성, 영어 목소리', 'aiden': '남성, 영어 목소리', 'ono_anna': '여성, 일본어 목소리'},
}


ENGINE_NOTES = {
    'supertonic-3': 'Supertonic 3 · 31개 언어 · CPU에서도 빠름 · 라이선스 OpenRAIL-M',
    'supertonic-2': 'Supertonic 2 · 한국어 등 5개 언어 · 가장 빠름 · 라이선스 OpenRAIL-M',
    'qwen3-tts': 'Qwen3-TTS (0.6B) · 10개 언어 · GPU 권장 (CPU는 낭독 길이의 3배 넘게 걸림) · 라이선스 Apache-2.0',
}


def _revoice(eng, c):
    """같은 모델을 다시 읽지 않고 목소리만 바꾼다."""
    import nd_audio
    e = c['engine']
    if isinstance(eng, nd_audio.Supertonic):
        from supertonic_helper import load_voice_style
        md = nd_config.model_dir(c)
        st = load_voice_style([os.path.join(md, 'voice_styles', f"{e['voice']}.json")])
        eng.styles = {'default': st, 'en': st}
    elif isinstance(eng, nd_audio.Qwen3):
        eng.voice = eng.en_voice = e['voice'].lower()
    return eng


def _samples_page(out, text=''):
    import html as H
    files = sorted(f for f in os.listdir(out) if f.endswith('.mp3') and '--' in f)
    groups = {}
    for f in files:
        en, v = f[:-4].split('--', 1)
        groups.setdefault(en, []).append((v, f))
    body = []
    order = ['supertonic-3', 'supertonic-2', 'qwen3-tts']
    for en, vs in sorted(groups.items(), key=lambda g: order.index(g[0]) if g[0] in order else 9):
        notes = VOICE_NOTES.get(en, {})
        rows = ''.join(
            f'<li><b>{H.escape(v)}</b> <span>{H.escape(notes.get(v, notes.get(v[:1], "")))}</span>'
            f'<audio controls preload="none" src="{H.escape(f)}"></audio></li>' for v, f in vs)
        body.append(f'<section><h2>{H.escape(en)}</h2><p>{H.escape(ENGINE_NOTES.get(en, ""))}</p><ol>{rows}</ol></section>')
    page = ('<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" '
            'content="width=device-width,initial-scale=1"><title>낭독 목소리 고르기</title>'
            '<meta name="claude:search" content="낭독 모델과 목소리를 고르기 위한 맛보기 모음. 같은 문장을 모델별·목소리별로 '
            '읽은 짧은 음성을 재생 버튼으로 들어 보고 비교한다. 오디오 샘플 목록.">'
            '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+KR:wght@400;600&display=swap" rel="stylesheet">'
            '<style>:root{color-scheme:light dark;--bg:light-dark(#fff,#111214);--ink:light-dark(#17181a,#ededee);'
            '--mute:light-dark(#6b6e74,#9a9ca2);--soft:light-dark(#f2f5f3,#1b1d1c);--acc:light-dark(#1f6b55,#6fc7a6)}'
            ':root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}'
            '*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);'
            'font:16px/1.55 "IBM Plex Sans KR",system-ui,sans-serif}main{max-width:720px;margin:0 auto;padding:28px 18px 56px}'
            'h1{font-size:34px;line-height:1.1;margin:0 0 8px}p{color:var(--mute);margin:0 0 8px}'
            'h2{font-size:18px;margin:32px 0 10px;color:var(--acc)}ol{list-style:none;padding:0;margin:0;display:grid;gap:8px}'
            'li{background:var(--soft);border-radius:14px;padding:12px 14px}li b{font-size:17px}'
            'li span{color:var(--mute);font-size:14px;margin-left:8px}audio{display:block;width:100%;margin-top:8px}'
            '</style></head><body><main><h1>낭독 목소리 고르기</h1>'
            f'<p>같은 문장을 모델과 목소리마다 읽었어요. 들어 보고 마음에 드는 이름을 알려 주세요.</p><p>문장: {H.escape(text)}</p>'
            + ''.join(body) + '</main></body></html>')
    p = os.path.join(out, 'index.html')
    open(p, 'w', encoding='utf-8').write(page)
    return p


# ---------------------------------------------------------------- prepare
def cmd_prepare(a):
    work, cfgp = paths(a)
    cfg = nd_config.load(cfgp)
    pid = safe_id(a.id)
    pdir = os.path.join(work, 'papers', pid)
    chdir = os.path.join(pdir, 'chapters')
    if os.path.exists(chdir) and not a.force:
        raise SystemExit(f'{pid}는 이미 준비돼 있어요. 다시 하려면 --force')
    shutil.rmtree(chdir, ignore_errors=True)
    os.makedirs(chdir, exist_ok=True)
    text, removed = nd_text.extract_any(a.input, cfg['filters'])
    open(os.path.join(pdir, 'source.txt'), 'w', encoding='utf-8').write(text)
    if cfg['chapters']['split'] and not a.no_split:
        chs, pat = nd_text.split_chapters(text, a.pattern)
    else:
        chs, pat = [('전체', text)], None
    rows = []
    for k, (title, body) in enumerate(chs):
        fn = f'{k:02d}.txt'
        open(os.path.join(chdir, fn), 'w', encoding='utf-8').write(body + '\n')
        cleaned = nd_text.clean(body, cfg['filters'])
        rows.append({'n': k, 'title': title, 'txt': f'papers/{pid}/chapters/{fn}', 'chars': len(cleaned),
                     'front': k == 0 and title == '제목과 요약'})
    lib = lib_load(work)
    old = next((p for p in lib['papers'] if p['id'] == pid), None)
    entry = {'id': pid, 'title': a.title, 'short': a.short or a.title, 'year': a.year,
             'added': (old or {}).get('added') or datetime.datetime.now().isoformat(timespec='seconds'),
             'source': os.path.basename(a.input), 'removed': removed, 'chapters': rows}
    if old:
        lib['papers'][lib['papers'].index(old)] = entry
    else:
        lib['papers'].append(entry)
    lib_save(work, lib)
    total = sum(r['chars'] for r in rows)
    print(f'[{pid}] 본문 {total:,}자 → 예상 낭독 약 {fmt(total / 5.2)} (1배속, 한국어 기준 어림)')
    print('뺀 부분:', removed or '없음')
    print('장 나누기:', f'패턴 {pat}' if pat else '장 제목을 못 찾아 한 덩어리로 둠 (--pattern 으로 정규식을 줄 수 있어요)')
    for r in rows:
        print(f"  {r['n']:02d}  {r['title'][:50]:<50}  {r['chars']:>7,}자")
    first = nd_text.sentences(nd_text.clean(chs[min(1, len(chs) - 1)][1], cfg['filters']), cfg['language'])[:3]
    print('거른 뒤 첫 문장 맛보기:')
    for s in first:
        print('   ', s['lang'], s['text'][:90])
    print(f'원고 폴더: {chdir}  (잘못 나뉜 곳은 NN.txt를 고쳐도 돼요. 첫 줄이 장 제목)')
    return 0


# ---------------------------------------------------------------- narrate
def chapter_items(body, cfg):
    sents = nd_text.sentences(nd_text.clean(body, cfg['filters']), cfg['language'])
    if cfg['reading']['english'] == 'skip':
        sents = [s for s in sents if s['lang'] != 'en']
    return [{'text': s['text'], 'lang': s['lang'], 'flag': 1 if s['para'] else 0} for s in sents]


def cmd_narrate(a):
    work, cfgp = paths(a)
    cfg = nd_config.load(cfgp)
    import nd_audio
    lib = lib_load(work)
    p = lib_paper(lib, a.id)
    pdir = os.path.join(work, 'papers', p['id'])
    os.makedirs(os.path.join(pdir, 'audio'), exist_ok=True)
    os.makedirs(os.path.join(pdir, 'captions'), exist_ok=True)
    want = {int(x) for x in a.chapters.split(',')} if a.chapters else None
    eng = None
    for ch in p['chapters']:
        if want is not None and ch['n'] not in want:
            continue
        mp3 = f"papers/{p['id']}/audio/{ch['n']:02d}.mp3"
        capf = f"papers/{p['id']}/captions/{ch['n']:02d}.json"
        if os.path.exists(os.path.join(work, mp3)) and ch.get('mp3') and not a.force:
            continue
        body = open(os.path.join(work, ch['txt']), encoding='utf-8').read()
        items = chapter_items(body, cfg)
        if not items:
            print(f"  {ch['n']:02d} 읽을 문장 없음, 건너뜀")
            continue
        eng = eng or nd_audio.make_engine(cfg)
        t0 = time.time()
        last = [0]

        def prog(i, n, _t):
            if time.time() - last[0] > 20:
                last[0] = time.time()
                print(f"    {ch['n']:02d} {i}/{n} 문장", flush=True)
        caps, dur = nd_audio.render(eng, items, os.path.join(work, mp3), cfg['reading']['speed'],
                                    cfg['reading']['pause'], '64k', prog)
        json.dump(caps, open(os.path.join(work, capf), 'w', encoding='utf-8'), ensure_ascii=False,
                  separators=(',', ':'))
        ch.update({'mp3': mp3, 'captions': capf, 'dur': round(nd_audio.duration(os.path.join(work, mp3)), 2),
                   'engine': f"{cfg['engine']['name']}:{cfg['engine']['voice']}"})
        lib_save(work, lib)
        print(f"  {ch['n']:02d} {ch['title'][:40]}  {fmt(ch['dur'])}  (합성 {time.time() - t0:.0f}초)", flush=True)
    if cfg['chapters']['full_file'] and all(c.get('mp3') for c in p['chapters']):
        lst = os.path.join(pdir, 'concat.txt')
        open(lst, 'w').write(''.join(f"file '{os.path.join(work, c['mp3'])}'\n" for c in p['chapters']))
        full = os.path.join(pdir, f"{p['id']}_전체.mp3")
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', full],
                       check=True)
        os.remove(lst)
        p['full'] = os.path.relpath(full, work)
        lib_save(work, lib)
        print('전체 파일:', full)
    tot = sum(c.get('dur', 0) for c in p['chapters'])
    print(f"[{p['id']}] 낭독 {sum(1 for c in p['chapters'] if c.get('mp3'))}/{len(p['chapters'])}개 장, {fmt(tot)}")
    return 0


# ---------------------------------------------------------------- study
def study_chapters(p, a=None):
    want = {int(x) for x in a.chapters.split(',')} if a is not None and getattr(a, 'chapters', None) else None
    return [c for c in p['chapters'] if not c.get('front') and (want is None or c['n'] in want)]


def norm(s):
    return re.sub(r'\s+', '', s)


def cmd_check_study(a):
    work, cfgp = paths(a)
    cfg = nd_config.load(cfgp)
    st = cfg['study']
    p = lib_paper(lib_load(work), a.id)
    sp = os.path.join(work, 'papers', p['id'], 'study.json')
    if not os.path.exists(sp):
        keys = [f"{c['n']:02d}" for c in study_chapters(p, a)]
        print(f'study.json이 없어요: {sp}\n필요한 장 번호: {keys}  (형식은 references/study-guide.md)')
        return 1
    j = json.load(open(sp, encoding='utf-8'))['chapters']
    probs = []
    for c in study_chapters(p, a):
        k = f"{c['n']:02d}"
        if k not in j:
            probs.append(f'{k}: 빠짐')
            continue
        body = norm(open(os.path.join(work, c['txt']), encoding='utf-8').read())
        e = j[k]
        if len(e.get('pre', [])) != st['pre_questions']:
            probs.append(f"{k}: 사전 질문 {len(e.get('pre', []))}개 (설정 {st['pre_questions']}개)")
        if len(e.get('summary', [])) != st['summary_sentences']:
            probs.append(f"{k}: 요약 {len(e.get('summary', []))}문장 (설정 {st['summary_sentences']}문장)")
        if len(e.get('quiz', [])) != st['quiz']:
            probs.append(f"{k}: 퀴즈 {len(e.get('quiz', []))}문항 (설정 {st['quiz']}문항)")
        for i, q in enumerate(e.get('quiz', [])):
            if not q.get('q') or not q.get('a'):
                probs.append(f'{k} 퀴즈{i + 1}: 질문이나 정답이 비었어요')
            ev = q.get('evidence', '')
            if not ev or norm(ev) not in body:
                probs.append(f'{k} 퀴즈{i + 1}: 근거 문장이 원고에 그대로 없어요 → {ev[:40]!r}')
    if probs:
        print('고칠 곳:')
        for x in probs:
            print('  ', x)
        return 1
    print(f"[{p['id']}] 학습 장치 원고 이상 없음 ({len(study_chapters(p, a))}개 장, 퀴즈 근거 모두 원고와 일치)")
    return 0


def study_items(e, cfg):
    L = PHRASES.get(cfg['language'], PHRASES['ko'])
    ml = cfg['language']

    def txt(seg, flag):
        return [{'text': s['text'], 'lang': s['lang'], 'flag': flag | (1 if i == 0 else 0)}
                for i, s in enumerate(nd_text.sentences(nd_text.clean(seg, cfg['filters']), ml))]
    pre = txt(L['pre_intro'], 8)
    qs = e.get('pre', [])
    if len(qs) == 1:
        pre += txt(qs[0], 1)
    else:
        for n, q in enumerate(qs):
            pre += txt(f"{L['ordinal'][min(n, 3)]} {q}", 1)
    pre += [0.8] + txt(L['pre_outro'], 8)
    post = txt(L['sum_intro'], 8) + txt(' '.join(e.get('summary', [])), 1) + [0.8] + txt(L['quiz_intro'], 8)
    for n, q in enumerate(e.get('quiz', [])):
        post += [0.6] + txt(f"{L['quiz_n'][min(n, 4)]} {q['q']}", 1) + [float(cfg['study']['answer_wait'])] + \
            txt(f"{L['answer']} {q['a']}", 4)
    return pre, post


def cmd_study_audio(a):
    work, cfgp = paths(a)
    cfg = nd_config.load(cfgp)
    if not cfg['study']['enabled']:
        print('설정에서 학습 장치가 꺼져 있어요 (study.enabled).')
        return 0
    if cmd_check_study(a):
        return 1
    import nd_audio
    lib = lib_load(work)
    p = lib_paper(lib, a.id)
    pdir = f"papers/{p['id']}"
    os.makedirs(os.path.join(work, pdir, 'study'), exist_ok=True)
    j = json.load(open(os.path.join(work, pdir, 'study.json'), encoding='utf-8'))['chapters']
    eng = nd_audio.make_engine(cfg)
    for c in study_chapters(p, a):
        k = f"{c['n']:02d}"
        pre, post = study_items(j[k], cfg)
        for nm, items in (('pre', pre), ('post', post)):
            rel = f'{pdir}/study/{k}_{nm}.mp3'
            if c.get(nm) and os.path.exists(os.path.join(work, rel)) and not a.force:
                continue
            caps, _ = nd_audio.render(eng, items, os.path.join(work, rel), cfg['reading']['speed'],
                                      cfg['reading']['pause'])
            c[nm] = {'mp3': rel, 'dur': round(nd_audio.duration(os.path.join(work, rel)), 2), 'captions': caps}
            lib_save(work, lib)
            print(f'  {rel}  {fmt(c[nm]["dur"])}', flush=True)
    print(f"[{p['id']}] 학습 장치 음성 완료")
    return 0


# ---------------------------------------------------------------- player
NOTE_FILTERS = {'references': '참고문헌', 'english_abstract': '영문 초록', 'tables': '표 칸', 'footnotes': '각주',
                'citations': '본문 인용 표시', 'hanja': '한자 병기'}
BG = {'brown': ['brown', '브라운 노이즈', 'audio/bg-brown.mp3'], 'rain': ['rain', '빗소리', 'audio/bg-rain.mp3'],
      'ambient': ['ambient', '앰비언트', 'audio/bg-ambient.mp3']}
LIMIT_TOTAL, LIMIT_FILE = 256 * 2 ** 20, 32 * 2 ** 20


def cmd_build_player(a):
    work, cfgp = paths(a)
    cfg = nd_config.load(cfgp)
    pc = cfg['player']
    lib = lib_load(work)
    papers = [p for p in lib['papers'] if any(c.get('mp3') for c in p['chapters'])]
    if a.include:
        inc = a.include.split(',')
        papers = [p for p in papers if p['id'] in inc]
    if pc['order'] == 'year':
        papers.sort(key=lambda p: (str(p.get('year') or '9999'), p['added']))
    else:
        papers.sort(key=lambda p: p['added'])
    out = os.path.abspath(a.out or os.path.join(work, 'player'))
    au = os.path.join(out, 'audio')
    os.makedirs(au, exist_ok=True)

    def enc(src_rel, name):
        dst = os.path.join(au, name)
        src = os.path.join(work, src_rel)
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-ac', '1', '-ar', '22050', '-b:a',
                            pc['bitrate'], dst], check=True)
        import nd_audio
        return f'audio/{name}', round(nd_audio.duration(dst))

    P, CAPS, keep = [], {}, set()
    for p in papers:
        chs, caps = [], []
        for c in p['chapters']:
            if not c.get('mp3'):
                continue
            k = c['n']
            src, d = enc(c['mp3'], f"{p['id']}-{k}.mp3")
            row = [c['title'], src, d]
            keep.add(os.path.basename(src))
            e = {'main': json.load(open(os.path.join(work, c['captions']), encoding='utf-8'))}
            if cfg['study']['enabled'] and c.get('pre') and c.get('post'):
                s1, d1 = enc(c['pre']['mp3'], f"{p['id']}-{k}-pre.mp3")
                s2, d2 = enc(c['post']['mp3'], f"{p['id']}-{k}-post.mp3")
                row += [s1, d1, s2, d2]
                keep |= {os.path.basename(s1), os.path.basename(s2)}
                e['pre'], e['post'] = c['pre']['captions'], c['post']['captions']
            chs.append(row)
            caps.append(e)
        P.append({'id': p['id'], 'title': p['title'], 'short': p['short'], 'chapters': chs})
        CAPS[p['id']] = caps
    bgs = [BG[b] for b in pc['background']]
    for b in pc['background']:
        shutil.copy(os.path.join(SKILL, 'assets', f'bg-{b}.mp3'), au)
        keep.add(f'bg-{b}.mp3')
    if pc['chime']:
        shutil.copy(os.path.join(SKILL, 'assets', 'chime.mp3'), au)
        keep.add('chime.mp3')
    for f in os.listdir(au):
        if f not in keep:
            os.remove(os.path.join(au, f))
    e = cfg['engine']
    voice = (f"{e['name'].replace('supertonic-', 'Supertonic ')} {e['voice']} 목소리" if e['name'] != 'command'
             else '사용자가 고른 낭독 프로그램')
    skipped = [v for k, v in NOTE_FILTERS.items() if cfg['filters'].get(k)]
    note = ('화면을 끄거나 다른 앱으로 가도 들으려면 이 페이지를 브라우저에서 열어 두세요. 잠금 화면과 알림창에서 재생, 일시정지, '
            '15초 이동, 장 이동을 할 수 있어요.')
    if any(len(r) > 3 for p in P for r in p['chapters']):
        note += ('<br>학습 장치를 켜면 장마다 낭독 앞에 "미리 생각해 볼 질문", 낭독 뒤에 "이 장의 핵심"과 "떠올려 보기" 퀴즈'
                 f"(질문, {cfg['study']['answer_wait']:g}초 멈춤, 정답)가 나와요.")
    if pc['captions']:
        note += '<br>자막은 지금 읽는 문장을 강조하고, 문장을 누르면 그 부분부터 들려요. 퀴즈 정답은 소리로 나오기 전까지 흐리게 가려 둬요.'
    note += f"<br>{voice} 낭독이에요." + (f" 읽지 않고 뺀 것: {', '.join(skipped)}." if skipped else '')
    key = pc['storage_key'] or ('nangdok-' + re.sub(r'\W+', '', pc['title'])[:24] + ':')
    import html as H
    h = open(os.path.join(SKILL, 'assets', 'player.tpl.html'), encoding='utf-8').read()
    js = lambda o: json.dumps(o, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')  # noqa: E731
    h = (h.replace('/*TITLE*/', H.escape(pc['title'])).replace('/*H1*/', H.escape(pc['title']))
         .replace('/*NOTE*/', note).replace('/*PAPERS*/[]', js(P)).replace('/*NS*/"nangdok:"', js(key))
         .replace('/*CHIME*/true', js(bool(pc['chime']))).replace('/*CAPSON*/true', js(bool(pc['captions'])))
         .replace('/*CAPS*/{}', js(CAPS if pc['captions'] else {})).replace('/*BGS*/[]', js(bgs)))
    open(os.path.join(out, 'index.html'), 'w', encoding='utf-8').write(h)
    sizes = [(os.path.join(dp, f), os.path.getsize(os.path.join(dp, f))) for dp, _, fs in os.walk(out) for f in fs]
    total = sum(s for _, s in sizes)
    big = [(f, s) for f, s in sizes if s > LIMIT_FILE]
    secs = sum(r[2] for p in P for r in p['chapters'])
    print(f'플레이어 폴더: {out}')
    print(f'{len(P)}편, 본문 {fmt(secs)}, 파일 {len(sizes)}개, 모두 {total / 2 ** 20:.1f}MB')
    if total > LIMIT_TOTAL:
        print(f'주의: Claude 페이지 한 버전은 모두 256MiB까지예요. --include 로 나눠 플레이어를 여러 개 만드세요.')
    for f, s in big:
        print(f'주의: {os.path.relpath(f, out)} {s / 2 ** 20:.1f}MB — Claude 페이지는 파일 하나 32MiB까지예요.')
    if not big and total <= LIMIT_TOTAL:
        print(f'Claude 페이지로 올릴 수 있는 크기예요 (남은 여유 약 {(LIMIT_TOTAL - total) / 2 ** 20:.0f}MB).')
    return 0


def cmd_status(a):
    work, cfgp = paths(a)
    lib = lib_load(work)
    if not lib['papers']:
        print('아직 준비한 글이 없어요.')
    for p in lib['papers']:
        n = len(p['chapters'])
        m = sum(1 for c in p['chapters'] if c.get('mp3'))
        s = sum(1 for c in study_chapters(p) if c.get('post'))
        print(f"{p['id']:<24} {str(p.get('year') or ''):<5} 낭독 {m}/{n}  학습장치 {s}/{len(study_chapters(p))}  "
              f"{fmt(sum(c.get('dur', 0) for c in p['chapters']))}  {p['short'][:40]}")
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--work')
    ap.add_argument('--config')
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('check')
    sub.add_parser('setup-model')
    s = sub.add_parser('samples')
    s.add_argument('--engine', help='설정과 다른 모델로 맛보기 (supertonic-3, supertonic-2, qwen3-tts)')
    s.add_argument('--voices', help='all 또는 쉼표로 (예: F1,M2). 기본 all')
    s.add_argument('--text')
    s = sub.add_parser('prepare')
    s.add_argument('input')
    s.add_argument('--id', required=True)
    s.add_argument('--title', required=True)
    s.add_argument('--short')
    s.add_argument('--year')
    s.add_argument('--pattern', help='장 제목 줄을 찾는 정규식')
    s.add_argument('--no-split', action='store_true')
    s.add_argument('--force', action='store_true')
    for nm in ('narrate', 'check-study', 'study-audio'):
        s = sub.add_parser(nm)
        s.add_argument('--id', required=True)
        s.add_argument('--force', action='store_true')
        s.add_argument('--chapters', help='장 번호, 예: 1,2,3 (기본: 모두)')
    s = sub.add_parser('build-player')
    s.add_argument('--include', help='넣을 id들, 쉼표로')
    s.add_argument('--out')
    sub.add_parser('status')
    a = ap.parse_args()
    fn = {'check': cmd_check, 'setup-model': cmd_setup_model, 'samples': cmd_samples, 'prepare': cmd_prepare,
          'narrate': cmd_narrate, 'check-study': cmd_check_study, 'study-audio': cmd_study_audio,
          'build-player': cmd_build_player, 'status': cmd_status}[a.cmd]
    sys.exit(fn(a) or 0)


if __name__ == '__main__':
    main()
