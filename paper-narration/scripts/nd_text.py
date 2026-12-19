"""낭독용 글 다루기: PDF·텍스트에서 본문 뽑기, 장 나누기, 거르기, 문장 나누기.

모든 거르기는 설정 파일의 "filters"로 켜고 끈다 (nd_config.DEFAULTS 참고).
"""
import collections
import re
import subprocess

# ---------------------------------------------------------------- PDF 본문 뽑기
RE_PAGENO = re.compile(r'^\s*(-\s*\d+\s*-|\d{1,4}|\d+\s*/\s*\d+)\s*$')
RE_FOOT_START = re.compile(r'^\s*(\d{1,2}\)|\*{1,3}\s|[\u00B9\u00B2\u00B3\u2070-\u2079]+)\s?')
RE_FRONT = re.compile(r'(https?://|doi\.org|DOI\s*:|E-?mail|@[\w.-]+\.\w{2,}|접수일|심사일|게재 ?확정|'
                      r'^\s*\*\s*(단독|교신|제1|공동)저자|Vol\.\s*\d|제\d+권 ?제\d+호|제\d+집 ?제\d+호|ISSN)', re.I)
RE_REF = re.compile(r'^\s*(참\s*고\s*문\s*헌|참고\s*자료|References|REFERENCES|Bibliography)\s*$')
RE_ABS_EN = re.compile(r'^\s*(Abstract|ABSTRACT)\s*$')
RE_TABLE_CAP = re.compile(r'^\s*(<\s*표\s*[\dⅠ-Ⅹ-]+\s*>|\[\s*표\s*[\dⅠ-Ⅹ-]+\s*\]|표\s*\d+\.|Table\s*\d+)')
RE_FIG_CAP = re.compile(r'^\s*(<\s*그림\s*[\d-]+\s*>|\[\s*그림\s*[\d-]+\s*\]|그림\s*\d+\.|Figure\s*\d+)')
RE_HEADING = re.compile(r'^\s*([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+\.|제?\s*\d{1,2}\s*장|\d{1,2}\.\s|[가-하]\.\s|\(\d{1,2}\)\s|'
                        r'\[\s*그림|\[\s*주제어|<\s*표|<\s*그림|요약$|국문\s*초록$)')
RE_CHAPTER_ANY = re.compile(r'^\s*([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+\s*\.|제?\s*\d{1,2}\s*장\.?)\s*\S')
RE_INLINE_FOOT = re.compile(r'(?<=[가-힣A-Za-z.,”’"\'):])\d{1,2}\)(?=[\s(“‘"가-힣.,]|$)')


def pdf_pages(pdf):
    raw = subprocess.run(['pdftotext', '-enc', 'UTF-8', pdf, '-'], capture_output=True, text=True,
                         check=True).stdout
    return [p.split('\n') for p in raw.split('\f')]


def _hkey(line):
    """쪽마다 쪽번호만 달라지는 머리말을 같은 줄로 보도록 앞뒤 숫자를 뗀다."""
    return re.sub(r'^\s*\d{1,4}\s+|\s+\d{1,4}\s*$', '', line.strip())


def extract_pdf(pdf, f):
    """f: filters dict. 반환 (본문 텍스트: 문단 하나가 한 줄, 뺀 부분 개수)"""
    pages = pdf_pages(pdf)
    removed = collections.Counter()
    headers = set()
    if f['page_headers']:
        cnt = collections.Counter(_hkey(l) for p in pages for l in set(p) if l.strip())
        headers = {k for k, c in cnt.items() if c >= 3 and 0 < len(k) < 80}
    lines, stop = [], False
    for pi, p in enumerate(pages):
        body = [l for l in p if l.strip()]
        if f['page_headers']:
            n0 = len(body)
            body = [l for l in body if _hkey(l) not in headers and not RE_PAGENO.match(l)]
            removed['머리말·쪽번호'] += n0 - len(body)
        if f['footnotes']:
            for i, l in enumerate(body):
                if RE_FOOT_START.match(l) and i > len(body) * 0.5:
                    removed['각주'] += 1
                    body = body[:i]
                    break
        for l in body:
            if f['references'] and RE_REF.match(l):
                stop = 'ref'
                removed['참고문헌 이후'] += 1
                break
            if stop == 'ref' and RE_ABS_EN.match(l) and not f['english_abstract']:
                stop = False
            if stop:
                continue
            if f['english_abstract'] and RE_ABS_EN.match(l) and pi >= len(pages) * 0.6:
                # 본문 뒤에 붙은 영문 초록(참고문헌 거르기를 껐을 때)
                stop = 'abs'
                removed['영문 초록'] += 1
                continue
            lines.append(l.rstrip())
        lines.append('')
    if f['front_matter']:
        n0 = len(lines)
        lines = [l for l in lines if not RE_FRONT.search(l)]
        removed['앞쪽 학술지 정보'] += n0 - len(lines)
    out, i = [], 0
    while i < len(lines):
        l = lines[i]
        if f['tables'] and RE_TABLE_CAP.match(l):
            out += ['', l.strip(), '']
            removed['표'] += 1
            i += 1
            # 캡션 뒤 짧은 줄(표 칸)을 건너뛰고, 긴 줄 두 줄이 이어지면(본문) 다시 읽는다
            while i < len(lines) and not (len(lines[i]) >= 43 and i + 1 < len(lines) and len(lines[i + 1]) >= 43) \
                    and not RE_CHAPTER_ANY.match(lines[i]):
                i += 1
            continue
        out.append(l)
        i += 1
    text = join_paragraphs(out)
    if f['english_abstract']:
        text, n = drop_front_english(text)
        if n:
            removed['앞쪽 영문 초록'] += n
    if f['footnote_marks']:
        text = '\n'.join(RE_INLINE_FOOT.sub('', p) for p in text.split('\n'))
    text = text.replace('< 요 약 >', '요약')
    return text, {k: v for k, v in removed.items() if v}


def _latin_heavy(s):
    return len(re.findall(r'[A-Za-z]', s)) > 2 * len(re.findall(r'[가-힣]', s)) + 20


def drop_front_english(text):
    """첫 장 제목 앞에 있는, 영어가 대부분인 문단(앞쪽 영문 초록·Key words)을 뺀다.
    영문 문단 끝에 한글 제목이 붙어 있으면 한글 부분은 남긴다."""
    paras = text.split('\n')
    end = next((i for i, p in enumerate(paras) if RE_CHAPTER_ANY.match(p)), len(paras))
    out, n = [], 0
    for i, p in enumerate(paras):
        if i < end and _latin_heavy(p):
            n += 1
            m = re.search(r'[가-힣][^A-Za-z]{4,}.*$', p)
            tail = m.group(0) if m and not _latin_heavy(m.group(0)) else ''
            if tail:
                out.append(tail.strip())
            continue
        out.append(p)
    return '\n'.join(out), n


def join_paragraphs(lines):
    """PDF 줄을 문단으로 잇는다. 한글끼리 끊긴 줄은 붙이고, 영문·숫자·문장부호 뒤는 띄운다."""
    nonempty = [l for l in lines if l]
    if not nonempty:
        return ''
    full = max(collections.Counter(len(l) for l in nonempty).most_common(1)[0][0] - 6, 30)
    paras, cur = [], ''
    for l in lines:
        s = l.strip()
        if s and RE_HEADING.match(s) and len(s) < full:
            if cur:
                paras.append(cur)
            paras.append(s)
            cur = ''
            continue
        if not s:
            if cur and (cur[-1] in '.?!”"’)' or len(cur) < full):
                paras.append(cur)
                cur = ''
            continue
        if not cur:
            cur = s
        else:
            a, b = cur[-1], s[0]
            joiner = '' if (re.match(r'[가-힣]', a) and re.match(r'[가-힣]', b)) else ' '
            if a == '-' and re.match(r'[A-Za-z]', b):
                joiner = ''
            cur += joiner + s
        if len(s) < full and s[-1] in '.?!”"’':
            paras.append(cur)
            cur = ''
        elif len(s) < full * 0.6:
            paras.append(cur)
            cur = ''
    if cur:
        paras.append(cur)
    return '\n'.join(paras)


def extract_any(path, f):
    if path.lower().endswith('.pdf'):
        return extract_pdf(path, f)
    text = open(path, encoding='utf-8').read()
    # 마크다운 표시는 읽지 않도록 걷어 낸다
    text = re.sub(r'^\s{0,3}#{1,6}\s*', '', text, flags=re.M)
    text = re.sub(r'(\*\*|__|`)', '', text)
    text = re.sub(r'!\[[^\]]*\]\([^)]*\)', '', text)
    text = re.sub(r'\[([^\]]+)\]\([^)]*\)', r'\1', text)
    removed = collections.Counter()
    if f['references']:
        out = []
        for l in text.split('\n'):
            if RE_REF.match(l):
                removed['참고문헌 이후'] += 1
                break
            out.append(l)
        text = '\n'.join(out)
    return text, {k: v for k, v in removed.items() if v}


# ---------------------------------------------------------------- 장 나누기
CHAPTER_PATTERNS = {
    'roman': r'^\s*[ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+\s*\.\s*\S',
    'roman-ascii': r'^\s*(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+\S',
    'jang': r'^\s*제?\s*\d{1,2}\s*장\.?\s*\S',
    'number': r'^\s*\d{1,2}\.\s+[가-힣A-Za-z]',
}


def find_headings(text, pattern=None):
    lines = text.split('\n')
    pats = [pattern] if pattern else [CHAPTER_PATTERNS[k] for k in ('roman', 'jang', 'roman-ascii', 'number')]
    for pat in pats:
        rx = re.compile(pat)
        hits = [i for i, l in enumerate(lines) if rx.match(l) and len(l.strip()) <= 60]
        if len(hits) >= 2:
            return lines, hits, pat
    return lines, [], None


def split_chapters(text, pattern=None, front_title='제목과 요약'):
    """반환 [(제목, 본문)], 0번은 첫 장 제목 앞(제목·초록) 부분."""
    lines, hits, pat = find_headings(text, pattern)
    if not hits:
        return [('전체', text)], None
    chs = []
    front = '\n'.join(lines[:hits[0]]).strip()
    if front:
        chs.append((front_title, front))
    for a, b in zip(hits, hits[1:] + [len(lines)]):
        title = re.sub(r'\s+', ' ', lines[a].strip())
        chs.append((title, '\n'.join(lines[a:b]).strip()))
    return chs, pat


# ---------------------------------------------------------------- 거르기·문장 나누기
HANJA = r'[\u3400-\u4DBF\u4E00-\u9FFF\uF900-\uFAFF]'
RE_HANJA_PAREN = re.compile(r'\s*[(（]\s*' + HANJA + r'[' + HANJA[1:-1] + r'\s·,]*[)）]')
YEAR = r'(?:19|20)\d{2}[a-z]?'
RE_PAREN = re.compile(r'\s*[(（]([^()（）]{1,250})[)）]')
RE_BARE_YEARS = re.compile(r'^\s*' + YEAR + r'(?:\s*[:,]\s*(?:p{1,2}\.\s*)?[\d\-–~]+)?(?:\s*[,;]\s*' + YEAR +
                           r'(?:\s*[:,]\s*(?:p{1,2}\.\s*)?[\d\-–~]+)?)*\s*$')
RE_NAME_YEAR = re.compile(r'[가-힣A-Za-z.&]\s*,\s*' + YEAR + r'(?![년\d])')
RE_FOOT_SUP = re.compile(r'[\u00B9\u00B2\u00B3\u2070-\u2079]+')
RE_FOOT_BRACKET = re.compile(r'\[\d{1,3}\]')
RE_FOOT_LINE = re.compile(r'^\s*(?:\d{1,3}\)|[\u00B9\u00B2\u00B3\u2070-\u2079]+)\s')
RE_TABLE_ROW = re.compile(r'(\t.*\t)|(\|.*\|)')
RE_ANGLE = re.compile(r'[<〈《]\s*([^<>〈〉《》]{1,40}?)\s*[>〉》]')


def _cite(m):
    inner = m.group(1)
    if RE_BARE_YEARS.match(inner) or RE_NAME_YEAR.search(inner):
        return ''
    return m.group(0)


def clean(text, f):
    """줄(문단) 단위로 거른다. f: filters dict."""
    out = []
    for line in text.splitlines():
        if f['tables'] and RE_TABLE_ROW.search(line):
            continue
        if f['footnotes'] and RE_FOOT_LINE.match(line):
            continue
        if f['figure_captions'] and RE_FIG_CAP.match(line):
            continue
        if f['hanja']:
            line = RE_HANJA_PAREN.sub('', line)
        if f['citations']:
            line = RE_PAREN.sub(_cite, line)
        if f['footnote_marks']:
            line = RE_FOOT_SUP.sub('', line)
            line = RE_FOOT_BRACKET.sub('', line)
        # <표 1>, 〈그림 2〉 같은 꺾쇠는 낭독 모델이 태그로 읽을 수 있어 벗긴다
        line = RE_ANGLE.sub(r'\1', line)
        line = re.sub(r'\s{2,}', ' ', line).strip()
        if line:
            out.append(line)
    return '\n'.join(out)


RE_SPLIT = re.compile(r'(?<=[.!?。？！])["”’)]?\s+|(?<=다\.)\s*')


def lang_of(s, main='ko'):
    hangul = len(re.findall(r'[가-힣]', s))
    latin = len(re.findall(r'[A-Za-z]', s))
    if main == 'ko':
        return 'en' if latin > hangul * 2 and latin > 10 else 'ko'
    return main


def sentences(text, main_lang='ko', max_len=220):
    """반환 [{'text','lang','para'}]. para=True면 문단의 첫 문장."""
    out = []
    for para in text.split('\n'):
        first = True
        for chunk in RE_SPLIT.split(para):
            chunk = (chunk or '').strip()
            if not chunk:
                continue
            pieces = []
            while len(chunk) > max_len:
                cut = chunk.rfind(',', 0, max_len)
                cut = cut if cut > 40 else max_len
                pieces.append(chunk[:cut + 1].strip())
                chunk = chunk[cut + 1:].strip()
            if chunk:
                pieces.append(chunk)
            # 'Ⅰ.' '1.' '가.' 같은 번호만 떨어져 나오면 다음 조각과 붙인다
            if out and RE_NUM_ONLY.match(out[-1]['text']) and out[-1].get('_para_line') == id(para):
                prev = out.pop()
                pieces[0] = prev['text'] + ' ' + pieces[0]
                first = prev['para']
            for p in pieces:
                out.append({'text': p, 'lang': lang_of(p, main_lang), 'para': first, '_para_line': id(para)})
                first = False
    for o in out:
        o.pop('_para_line', None)
    return out


RE_NUM_ONLY = re.compile(r'^\s*([ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩ]+|\d{1,2}|[가-하]|[A-Za-z]|제?\s*\d{1,2}\s*장)\s*\.\s*$')
