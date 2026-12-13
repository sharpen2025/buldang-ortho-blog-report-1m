# -*- coding: utf-8 -*-
"""샤픈 블로그 운영 보고서 표준안 v1 생성기 (불당교정치과 1호)
A4 세로 페이지 단위. 1장 표지, 2장 대표 인사, 3장 요약, 4~5장 지난 한 주 변화, 이후 누적 성과.
"""
import json, re, base64, html, os, collections, urllib.parse, datetime

B = os.path.dirname(os.path.abspath(__file__))
D = B + '/data'; I = B + '/img'
OUT = B + '/out'; os.makedirs(OUT, exist_ok=True)
esc = html.escape
L = lambda f: json.load(open(f'{D}/{f}', encoding='utf-8'))

def b64(p, mime='image/jpeg'):
    return f'data:{mime};base64,' + base64.b64encode(open(p, 'rb').read()).decode()

# ------------------------------------------------------------------ 보고서 설정
CFG = dict(
    client='불당교정치과', blog='불당치과교정과치과의원, 천안 치아교정', to='김창환 대표원장님께',
    period=('2026-11-19', '2026-12-13'), written='2026년 12월 13일', issue='제1호',
    kind='1개월 결산 · 지난 한 주 변화',
    this_w=('2026-12-06', '2026-12-12'), prev_w=('2026-11-29', '2026-12-05'),
    today_cv=47, today_time='21:50', rank_time='12월 13일 밤 9시 47분 ~ 10시 3분',
)
WD = '월화수목금토일'
def dt(s): return datetime.date.fromisoformat(s)
def md(s): d = dt(s); return f'{d.month}.{d.day}'
def mdw(s): d = dt(s); return f'{d.month}.{d.day}({WD[d.weekday()]})'

# ------------------------------------------------------------------ 데이터
daily = L('daily.json'); days, cv, uv = daily['days'], daily['cv'], daily['uv']
CV = dict(zip(days, cv)); UV = dict(zip(days, uv))
def rng(a, b):
    x = dt(a); out = []
    while x <= dt(b): out.append(x.isoformat()); x += datetime.timedelta(days=1)
    return out
TW = rng(*CFG['this_w']); PW = rng(*CFG['prev_w'])
cv_t, cv_p = sum(CV[d] for d in TW), sum(CV[d] for d in PW)
uv_t, uv_p = sum(UV[d] for d in TW), sum(UV[d] for d in PW)
CV_SUM, UV_SUM = sum(cv), sum(uv)

# 유입 (일별)
ref = L('stat_ref_daily.json')
def grp(name):
    if '통합검색' in name or '검색_기타' in name: return '네이버 통합검색'
    if '블로그검색' in name: return '네이버 블로그 검색'
    if '플레이스' in name: return '네이버 플레이스(지도)'
    if '블로그_' in name: return '네이버 블로그 안'
    if '메인' in name: return '네이버 메인'
    return '그 밖의 사이트'
GROUPS = ['네이버 통합검색', '네이버 블로그 검색', '네이버 플레이스(지도)', '네이버 블로그 안', '네이버 메인', '그 밖의 사이트']
def ref_agg(dd):
    g = collections.Counter(); q = collections.Counter()
    for d in dd:
        v = ref.get(d)
        if not v: continue
        for s in v['result']['statDataList']:
            r = s['data'].get('rows') if isinstance(s.get('data'), dict) else None
            if s['dataId'] == 'refererTotal':
                for a, c in zip(r['referrerDomain'], r['cv']): g[grp(a)] += c
            if s['dataId'] == 'refererDetail':
                for u, c in zip(r['referrerUrl'], r['cv']):
                    qs = urllib.parse.parse_qs(urllib.parse.urlparse(u).query)
                    if 'query' in qs: q[qs['query'][0].strip()] += c
    return g, q
G_t, Q_t = ref_agg(TW); G_p, Q_p = ref_agg(PW); G_all, Q_all = ref_agg(days)
def srch(g): return g['네이버 통합검색'] + g['네이버 블로그 검색']
REF_t, REF_p, REF_all = sum(G_t.values()), sum(G_p.values()), sum(G_all.values())
SS_t, SS_p, SS_all = srch(G_t) / REF_t * 100, srch(G_p) / REF_p * 100, srch(G_all) / REF_all * 100
PL_t, PL_p, PL_all = G_t['네이버 플레이스(지도)'], G_p['네이버 플레이스(지도)'], G_all['네이버 플레이스(지도)']
brand = lambda q: sum(c for k, c in q.items() if '불당' in k.replace(' ', ''))
BR_t, BR_p = brand(Q_t), brand(Q_p)
new_q = [k for k, c in Q_t.most_common() if k not in Q_p][:14]

# 인기 글 (일별 순위 합산)
rk = L('stat_rank_daily.json')
def post_agg(dd):
    c = collections.Counter(); t = {}
    for d in dd:
        v = rk.get(d)
        if not v: continue
        r = v['result']['statDataList'][0]['data']['rows']
        for u, n, ti, cd in zip(r['uri'], r['cv'], r['title'], r['createDate']):
            c[u] += n; t[u] = (ti, cd)
    return c, t
P_t, T_t = post_agg(TW); P_p, T_p = post_agg(PW); P_all, T_all = post_agg(days)
rank_p = {u: i + 1 for i, (u, _) in enumerate(P_p.most_common())}

# 공개 글, 대표 검색어 순위
CAT = {'1': '교정 고민 해결', '6': '교정 상식 O/X', '7': '이슈로 보는 교정'}
pub = L('posts_public.json'); mains = {m['logNo']: m for m in L('mains.json')}
topics = L('topics.json')
rkm = {(r['day'], r['slot']): r for r in L('rank_mains.json')}
for p in pub:
    m = re.match(r'(\d{4})\. (\d+)\. (\d+)\.', p['date'])
    p['iso'] = f'2026-{int(m.group(2)):02d}-{int(m.group(3)):02d}' if m else '2026-12-13'
    mm = mains.get(p['logNo'], {})
    p['slot'] = mm.get('slot', ''); p['main'] = mm.get('main', '')
    p['topic'] = topics.get(p['main'], '')
    r = rkm.get((mm.get('day'), mm.get('slot')))
    p['rank'] = r['self_rank'] if r else None
pub.sort(key=lambda x: (x['iso'], x['slot']))
NPUB = len(pub)
posts_t = [p for p in pub if CFG['this_w'][0] <= p['iso'] <= CFG['this_w'][1]]
posts_p = [p for p in pub if CFG['prev_w'][0] <= p['iso'] <= CFG['prev_w'][1]]
def rdist(ps):
    rs = [p['rank'] for p in ps]
    return [sum(1 for r in rs if r and r <= 3), sum(1 for r in rs if r and 4 <= r <= 10),
            sum(1 for r in rs if r and 11 <= r <= 30), sum(1 for r in rs if not r)]
RD_all = rdist(pub); R1 = sum(1 for p in pub if p['rank'] == 1); R30 = NPUB - RD_all[3]
COH = [('11.19~11.25', '2026-11-19', '2026-11-25'), ('11.26~12.2', '2026-11-26', '2026-12-02'),
       ('12.3~12.9', '2026-12-03', '2026-12-09'), ('12.10~12.13', '2026-12-10', '2026-12-13')]
COHD = [(n, rdist([p for p in pub if s <= p['iso'] <= e])) for n, s, e in COH]

r22 = L('rank_2203.json'); R22 = {r['kw']: r for r in r22}
EXPO = [('11.19', '천안 앞니부분교정', '224483332273'), ('11.22', '천안교정치과', '224483414155'),
        ('12.2', '천안 벌어진앞니교정', '224496382787'), ('12.4', '아산 주걱턱교정', '224496404348'),
        ('12.6', '탕정 치아교정', '224496421114'), ('12.8', '배방 치아교정', '224496436511'),
        ('12.10', '천안 투명교정', '224505547687'), ('12.12', '아산 어린이교정', '224505566136')]
def own_rank(kw, ln):
    for r, l in R22[kw]['tab_hits']:
        if l == ln: return r
EXTRA = ['천안치아교정', '천안 교정', '아산교정치과', '아산치아교정', '탕정교정치과', '배방교정치과', '불당동교정치과', '불당교정치과']

dd = L('stat_demo_dev.json'); mm_, ff_ = dd['demoAgg']['m'], dd['demoAgg']['f']
AGES = ['0-12', '13-18', '19-24', '25-29', '30-34', '35-39', '40-44', '45-49', '50-54', '55-59', '60+']
DEMO_T = mm_[0] + ff_[0]
AGE = [(a, (mm_[i + 1] + ff_[i + 1]) / DEMO_T * 100) for i, a in enumerate(AGES)]
F_P = ff_[0] / DEMO_T * 100
MOB_P = dd['devAgg']['mobile'] / (dd['devAgg']['mobile'] + dd['devAgg']['pc']) * 100

cat_c = collections.Counter(CAT[p['cat']] for p in pub)
top_c = collections.Counter(p['topic'] for p in pub if p['topic'])

# ------------------------------------------------------------------ 색, 도우미
NAVY, DEEP, SKY, GREEN, LIME, GREY, LG, AMB, RED = '#00548F', '#0B2E52', '#9db8d2', '#4f8a24', '#84C048', '#c9d2dc', '#e8edf2', '#b7791f', '#c0392b'
def pct(a, b): return (a - b) / b * 100 if b else 0
def delta(a, b, unit='%', p=1, pp=False):
    v = (a - b) if pp else pct(a, b)
    if abs(v) < 0.05: return '<span class="dl eq">변화 없음</span>'
    cls = 'up' if v > 0 else 'dn'; ar = '▲' if v > 0 else '▼'
    u = '%p' if pp else unit
    return f'<span class="dl {cls}">{ar} {abs(v):.{p}f}{u}</span>'
def ddelta(a, b, unit=''):
    v = a - b
    if v == 0: return '<span class="dl eq">변화 없음</span>'
    return f'<span class="dl {"up" if v > 0 else "dn"}">{"▲" if v > 0 else "▼"} {abs(v)}{unit}</span>'

def spark(vals, w=150, h=40, color=NAVY, hl=None):
    mx = max(vals) or 1; n = len(vals)
    pts = [(4 + i * (w - 8) / (n - 1), h - 4 - (h - 10) * v / mx) for i, v in enumerate(vals)]
    area = f'M{pts[0][0]:.1f},{h-2} ' + ' '.join(f'L{x:.1f},{y:.1f}' for x, y in pts) + f' L{pts[-1][0]:.1f},{h-2} Z'
    s = f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}" class="spark"><path d="{area}" fill="{color}" opacity=".10"/>'
    s += f'<polyline fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>'
    if hl:
        for i in hl:
            s += f'<circle cx="{pts[i][0]:.1f}" cy="{pts[i][1]:.1f}" r="2.6" fill="{color}"/>'
    return s + '</svg>'

def donut(segs, size=150, th=24, center='', sub=''):
    tot = sum(v for _, v, _ in segs) or 1
    r = (size - th) / 2; c = size / 2; C = 2 * 3.14159265 * r
    s = f'<svg viewBox="0 0 {size} {size}" width="{size}" height="{size}" class="donut"><circle cx="{c}" cy="{c}" r="{r}" fill="none" stroke="{LG}" stroke-width="{th}"/>'
    off = 0
    for _, v, col in segs:
        ln = C * v / tot
        s += f'<circle cx="{c}" cy="{c}" r="{r}" fill="none" stroke="{col}" stroke-width="{th}" stroke-dasharray="{ln:.2f} {C-ln:.2f}" stroke-dashoffset="{-off:.2f}" transform="rotate(-90 {c} {c})"/>'
        off += ln
    s += f'<text x="{c}" y="{c+2}" text-anchor="middle" font-size="{size*0.17:.0f}" font-weight="800" fill="{DEEP}">{center}</text>'
    if sub: s += f'<text x="{c}" y="{c+size*0.14:.0f}" text-anchor="middle" font-size="{size*0.075:.0f}" fill="#7b8594">{sub}</text>'
    return s + '</svg>'

def legend(items):
    return '<div class="lg">' + ''.join(f'<span><i style="background:{c}"></i>{esc(n)}</span>' for n, c in items) + '</div>'

def hbars(rows, color=NAVY, unit='', mx=None, lw=150, fmt='{:.0f}'):
    mx = mx or max(v for _, v in rows) or 1
    o = '<div class="hb">'
    for n, v in rows:
        o += f'<div class="hr" style="grid-template-columns:{lw}px 1fr 64px"><span class="hl">{esc(n)}</span><span class="ht"><b style="width:{max(v/mx*100,1.5):.1f}%;background:{color}"></b></span><span class="hv">{fmt.format(v)}{unit}</span></div>'
    return o + '</div>'

def pair_bars(rows, lw=150, unit='회'):
    """rows: (label, prev, this)"""
    mx = max(max(a, b) for _, a, b in rows) or 1
    o = '<div class="pb2">'
    for n, a, b in rows:
        o += (f'<div class="pr" style="grid-template-columns:{lw}px 1fr 92px"><span class="hl">{esc(n)}</span>'
              f'<span class="pt"><b class="p" style="width:{max(a/mx*100,1):.1f}%"></b><b class="t" style="width:{max(b/mx*100,1):.1f}%"></b></span>'
              f'<span class="pv"><em>{a}</em> → <b>{b}</b>{unit}</span></div>')
    return o + '</div>'

def week_overlay(w=640, h=300):
    Lp, R, T, Bt = 38, 40, 22, 40
    mx = 80; n = 7; step = (w - Lp - R) / (n - 1)
    def y(v): return T + (h - T - Bt) * (1 - v / mx)
    s = f'<svg viewBox="0 0 {w} {h}" class="ch">'
    for g in (0, 20, 40, 60, 80):
        s += f'<line x1="{Lp}" x2="{w-R}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="#e6e9ee"/><text x="{Lp-8}" y="{y(g)+4:.1f}" font-size="11" text-anchor="end" fill="#8a93a0">{g}</text>'
    for i in range(n):
        x = Lp + i * step
        s += f'<text x="{x:.1f}" y="{h-Bt+18}" font-size="12" font-weight="700" text-anchor="middle" fill="#4a5566">{WD[dt(TW[i]).weekday()]}</text>'
        s += f'<text x="{x:.1f}" y="{h-Bt+33}" font-size="10" text-anchor="middle" fill="#9aa3af">{md(PW[i])} / {md(TW[i])}</text>'
    for series, col, dash, lab in ((PW, SKY, '5 4', True), (TW, NAVY, '', True)):
        pts = [(Lp + i * step, y(CV[d])) for i, d in enumerate(series)]
        s += f'<polyline fill="none" stroke="{col}" stroke-width="{2.4 if not dash else 2}" stroke-dasharray="{dash}" stroke-linejoin="round" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"/>'
        for k, ((a, b), d) in enumerate(zip(pts, series)):
            s += f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{4 if not dash else 3}" fill="#fff" stroke="{col}" stroke-width="2"/>'
            other = CV[PW[k]] if not dash else CV[TW[k]]
            above = CV[d] >= other
            yy = b - 11 if above else b + 19
            if not dash:
                s += f'<text x="{a:.1f}" y="{yy:.1f}" font-size="12.5" font-weight="800" text-anchor="middle" fill="{DEEP}">{CV[d]}</text>'
            else:
                s += f'<text x="{a:.1f}" y="{yy:.1f}" font-size="11" text-anchor="middle" fill="#7f9bb8">{CV[d]}</text>'
    return s + '</svg>'

def daily_chart(w=682, h=250):
    Lp, R, T, Bt = 34, 6, 20, 34
    n = len(days) + 1; bw = (w - Lp - R) / n; mx = 80
    def y(v): return T + (h - T - Bt) * (1 - v / mx)
    s = f'<svg viewBox="0 0 {w} {h}" class="ch">'
    for g in (0, 20, 40, 60, 80):
        s += f'<line x1="{Lp}" x2="{w-R}" y1="{y(g):.1f}" y2="{y(g):.1f}" stroke="#e6e9ee"/><text x="{Lp-6}" y="{y(g)+4:.1f}" font-size="10.5" text-anchor="end" fill="#8a93a0">{g}</text>'
    # 지난 한 주 배경
    i0 = days.index(TW[0]); s += f'<rect x="{Lp+i0*bw:.1f}" y="{T-6}" width="{bw*7:.1f}" height="{h-T-Bt+6}" fill="#eaf2e1" rx="6"/>'
    s += f'<text x="{Lp+(i0+3.5)*bw:.1f}" y="{T+6}" font-size="10.5" font-weight="700" text-anchor="middle" fill="{GREEN}">지난 한 주</text>'
    pts = []
    for i, d in enumerate(days):
        x = Lp + i * bw; hh = (h - T - Bt) * CV[d] / mx
        s += f'<rect x="{x+bw*.17:.1f}" y="{h-Bt-hh:.1f}" width="{bw*.66:.1f}" height="{hh:.1f}" rx="2.5" fill="{NAVY}"/>'
        pts.append((x + bw / 2, y(UV[d])))
        if i % 3 == 0 or i == len(days) - 1:
            s += f'<text x="{x+bw/2:.1f}" y="{h-Bt+15}" font-size="10" text-anchor="middle" fill="#6b7480">{md(d)}</text>'
    x = Lp + len(days) * bw; hh = (h - T - Bt) * CFG['today_cv'] / mx
    s += f'<rect x="{x+bw*.17:.1f}" y="{h-Bt-hh:.1f}" width="{bw*.66:.1f}" height="{hh:.1f}" rx="2.5" fill="none" stroke="{NAVY}" stroke-dasharray="3 2" stroke-width="1.3"/>'
    s += f'<text x="{x+bw/2:.1f}" y="{h-Bt+15}" font-size="10" text-anchor="middle" fill="#6b7480">12.13</text>'
    s += f'<polyline fill="none" stroke="{LIME}" stroke-width="2.2" stroke-linejoin="round" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"/>'
    for a, b in pts: s += f'<circle cx="{a:.1f}" cy="{b:.1f}" r="2.2" fill="{GREEN}"/>'
    return s + '</svg>'

def week_cols(vals, labels, subs, w=300, h=190, color=NAVY, hlast=True):
    mx = max(vals); n = len(vals); bw = w / n
    s = f'<svg viewBox="0 0 {w} {h}" class="ch">'
    for i, v in enumerate(vals):
        bh = (h - 62) * v / mx; x = i * bw
        col = color if (i == n - 1 and hlast) else SKY
        s += f'<rect x="{x+bw*.2:.1f}" y="{h-40-bh:.1f}" width="{bw*.6:.1f}" height="{bh:.1f}" rx="6" fill="{col}"/>'
        s += f'<text x="{x+bw/2:.1f}" y="{h-46-bh:.1f}" font-size="15" font-weight="800" text-anchor="middle" fill="{DEEP}">{v:g}</text>'
        s += f'<text x="{x+bw/2:.1f}" y="{h-22}" font-size="12" font-weight="700" text-anchor="middle" fill="#4a5566">{labels[i]}</text>'
        s += f'<text x="{x+bw/2:.1f}" y="{h-7}" font-size="10" text-anchor="middle" fill="#9aa3af">{subs[i]}</text>'
    return s + '</svg>'

def rank_dots(rows, w=682, rowh=30, lw=150):
    """rows: (label, rank or None, extra ranks list, int_page bool)"""
    h = rowh * len(rows) + 34; x0 = lw; x1 = w - 70
    def X(r): return x0 + (x1 - x0) * (r - 1) / 29
    s = f'<svg viewBox="0 0 {w} {h}" class="ch">'
    for z, lab in ((1, '1위'), (3, '3위'), (10, '10위'), (20, '20위'), (30, '30위')):
        s += f'<line x1="{X(z):.1f}" x2="{X(z):.1f}" y1="6" y2="{h-26}" stroke="#e6e9ee"/><text x="{X(z):.1f}" y="{h-10}" font-size="10.5" text-anchor="middle" fill="#8a93a0">{lab}</text>'
    s += f'<rect x="{X(1)-8:.1f}" y="4" width="{X(3)-X(1)+16:.1f}" height="{h-30}" rx="8" fill="#eef6e6"/>'
    for i, (lab, r, ex, ip) in enumerate(rows):
        yy = 6 + i * rowh + rowh / 2
        s += f'<text x="0" y="{yy+4:.1f}" font-size="12.5" font-weight="700" fill="{DEEP}">{esc(lab)}</text>'
        s += f'<line x1="{X(1):.1f}" x2="{X(30):.1f}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#d7dde4" stroke-dasharray="2 3"/>'
        for e in ex:
            s += f'<circle cx="{X(e):.1f}" cy="{yy:.1f}" r="4.5" fill="#fff" stroke="{SKY}" stroke-width="2"/>'
        if r:
            col = GREEN if r <= 3 else NAVY
            s += f'<circle cx="{X(r):.1f}" cy="{yy:.1f}" r="9" fill="{col}"/><text x="{X(r):.1f}" y="{yy+4:.1f}" font-size="10" font-weight="800" text-anchor="middle" fill="#fff">{r}</text>'
        tag = ('<tspan fill="%s">통합 첫 페이지</tspan>' % GREEN) if ip else '<tspan fill="#9aa3af">통합 밖</tspan>'
        s += f'<text x="{w}" y="{yy+4:.1f}" font-size="10.5" font-weight="700" text-anchor="end">{tag}</text>'
    return s + '</svg>'

def stack100(parts, h=24):
    tot = sum(v for _, v, _ in parts) or 1
    o = f'<div class="st" style="height:{h}px">'
    for n, v, c in parts:
        if v: o += f'<div style="width:{v/tot*100:.2f}%;background:{c}">{v if v/tot>0.07 else ""}</div>'
    return o + '</div>'

LOGO = b64(f'{I}/logo.png', 'image/png')
IMG = {k: b64(f'{I}/{k}.jpg') for k in ('c_srch_asan', 'c_srch_baebang', 'cov0', 'cov1', 'cov2', 'cov3')}

# ------------------------------------------------------------------ 페이지
PAGES = []
TOTAL = '{TOTAL}'
def page(body, num, sec='', cls=''):
    head = '' if cls == 'cover' else (
        f'<div class="ph"><span class="pb"><img src="{LOGO}" alt="">{esc(CFG["client"])} 블로그 운영 보고서</span>'
        f'<span>{esc(sec)}</span><span class="pn">{num:02d} / {TOTAL}</span></div>')
    PAGES.append(f'<section class="page {cls}" id="p{num}">{head}<div class="pc">{body}</div></section>')

def H(no, title, lead=''):
    return f'<div class="sh"><span class="no">{no}</span><h2>{title}</h2>{f"<p class=lead>{lead}</p>" if lead else ""}</div>'

# 1. 표지 -----------------------------------------------------------
cover_graph = spark(cv, w=700, h=230, color='#84C048')
p1 = f'''
<div class="cv-top"><span class="brand"><img src="{LOGO}" alt="샤픈"><b>SHARPEN</b><em>샤픈</em></span><span class="cv-no">{CFG["issue"]}</span></div>
<div class="cv-mid">
  <span class="cv-kicker">네이버 블로그 운영 보고서</span>
  <h1><span class="cv-client">{esc(CFG["client"])}</span>블로그 운영<br>보고서</h1>
  <p class="cv-kind">{CFG["kind"]}</p>
  <div class="cv-period"><div><span>보고 기간</span><b>{CFG["period"][0].replace("-", ".")} ~ {md(CFG["period"][1])}</b></div><div><span>지난 한 주</span><b>{md(CFG["this_w"][0])} ~ {md(CFG["this_w"][1])}</b></div><div><span>작성일</span><b>{CFG["written"]}</b></div></div>
</div>
<div class="cv-graph">{cover_graph}<span class="cv-glab">하루 조회수 흐름, 11.19 ~ 12.12</span></div>
<div class="cv-bot"><div><span>받는 분</span><b>{esc(CFG["to"])}</b></div><div><span>블로그</span><b>{esc(CFG["blog"])}</b></div><div><span>작성</span><b>샤픈(SHARPEN)</b></div></div>
'''
page(p1, 1, cls='cover')

wavg0 = sum(CV[d] for d in rng('2026-11-19', '2026-11-25')) / 7
# 2. 대표 인사 ------------------------------------------------------
toc = [('03', '한눈에 보기'), ('04', '지난 한 주 변화 ①  방문'), ('05', '지난 한 주 변화 ②  유입과 인기 글'),
       ('06', '한 달 흐름'), ('07', '누가, 어디서 왔나'), ('08', '검색 노출'), ('09', '올린 글'),
       ('10', '운영과 품질 관리'), ('11', '다음 주 계획과 부탁드릴 것'), ('12', '부록, 전체 글 목록')]
p2 = f'''
{H("인사", "원장님께 드리는 말씀")}
<div class="letter">
  <p class="hi">원장님, 안녕하세요.<br>샤픈 대표 장준무입니다.</p>
  <p>첫 한 달은 블로그의 기초를 놓는 기간이었습니다. 글이 쌓이면서 검색으로 찾아오는 분이 늘고 있고, 지역 검색어 글은 블로그 검색 앞쪽에 자리 잡기 시작했습니다.</p>
  <p>다음 달에는 표준에 맞춘 글로 노출 글의 순위를 꾸준히 기록하고, 원장님께서 알려 주시는 내용으로 글을 더 정확하게 다듬겠습니다. 궁금하신 점은 언제든 편하게 말씀해 주세요.</p>
  <div class="sig"><img src="{LOGO}" alt=""><div><b>샤픈(SHARPEN) 대표 장준무</b><span>{CFG["written"]}</span></div></div>
</div>
<div class="g2 mt24">
  <div class="card tone">
    <h3>이 보고서의 숫자</h3>
    <ul class="ck">
      <li>방문 숫자는 네이버 블로그 통계 화면에서 그대로 옮겼습니다.</li>
      <li>검색 순위는 로그인하지 않은 상태로 네이버를 직접 검색해 확인했습니다.</li>
      <li>확인하지 못한 값은 비워 두고 그렇다고 적었습니다.</li>
    </ul>
  </div>
  <div class="card">
    <h3>차례</h3>
    <ol class="toc">{"".join(f"<li><b>{n}</b>{t}</li>" for n, t in toc)}</ol>
  </div>
</div>
<div class="strip mt24">
  <div><span>지난 한 주 조회수</span><b>{pct(cv_t, cv_p):+.0f}%</b><em>{cv_p}회 → {cv_t}회</em></div>
  <div><span>블로그 검색 1위 글</span><b>{R1}편</b><em>공개 글 {NPUB}편 중</em></div>
  <div><span>하루 평균 조회수</span><b>{wavg0:.1f} → {cv_t/7:.1f}</b><em>첫 주 → 지난 한 주</em></div>
</div>
'''
page(p2, 2, '대표 인사')

def two_weeks(w=690, h=200):
    dd2 = PW + TW; mx = max(CV[d] for d in dd2) * 1.18; bw = w / 14
    s = f'<svg viewBox="0 0 {w} {h}" class="ch">'
    s += f'<rect x="{bw*7-4:.1f}" y="0" width="{bw*7+4:.1f}" height="{h-34}" rx="8" fill="#eef4fa"/>'
    s += f'<text x="{bw*3.5:.1f}" y="14" font-size="11" font-weight="700" text-anchor="middle" fill="#7f9bb8">그 전 주 합계 {cv_p}회</text>'
    s += f'<text x="{bw*10.5:.1f}" y="14" font-size="11" font-weight="800" text-anchor="middle" fill="{NAVY}">지난 한 주 합계 {cv_t}회</text>'
    for i, d in enumerate(dd2):
        v = CV[d]; bh = (h - 70) * v / mx; x = i * bw
        col = NAVY if i >= 7 else SKY
        s += f'<rect x="{x+bw*.2:.1f}" y="{h-34-bh:.1f}" width="{bw*.6:.1f}" height="{bh:.1f}" rx="4" fill="{col}"/>'
        s += f'<text x="{x+bw/2:.1f}" y="{h-39-bh:.1f}" font-size="11" font-weight="800" text-anchor="middle" fill="{DEEP if i>=7 else "#7f9bb8"}">{v}</text>'
        s += f'<text x="{x+bw/2:.1f}" y="{h-18}" font-size="10" text-anchor="middle" fill="#6b7480">{md(d)}</text>'
        s += f'<text x="{x+bw/2:.1f}" y="{h-5}" font-size="9.5" text-anchor="middle" fill="#9aa3af">{WD[dt(d).weekday()]}</text>'
    return s + '</svg>'

# 3. 한눈에 보기 ----------------------------------------------------
tw_cv = [CV[d] for d in TW]; pw_cv = [CV[d] for d in PW]
kpis = [
    ('공개된 글', f'{NPUB}', '편', f'지난 한 주 +{len(posts_t)}편', spark([sum(1 for p in pub if p["iso"] <= d) for d in days], color=NAVY)),
    ('지난 한 주 조회수', f'{cv_t}', '회', delta(cv_t, cv_p) + f'<small>그 전 주 {cv_p}</small>', spark(tw_cv, hl=[6])),
    ('지난 한 주 방문자', f'{uv_t}', '명', delta(uv_t, uv_p) + f'<small>그 전 주 {uv_p}</small>', spark([UV[d] for d in TW], color=GREEN, hl=[6])),
    ('하루 평균 조회수', f'{cv_t/7:.1f}', '회', delta(cv_t / 7, cv_p / 7, '회', pp=True).replace('%p', '회') + f'<small>그 전 주 {cv_p/7:.1f}</small>', spark([sum(cv[i:i+7])/7 for i in range(len(cv)-6)])),
    ('검색으로 들어온 비율', f'{SS_t:.1f}', '%', delta(round(SS_t, 1), round(SS_p, 1), pp=True) + f'<small>그 전 주 {SS_p:.1f}%</small>', ''),
    ('플레이스(지도)에서 온 방문', f'{PL_t}', '회', ddelta(PL_t, PL_p, '회') + f'<small>그 전 주 {PL_p}</small>', ''),
]
kh = ''
for n, v, u, d, sp in kpis:
    kh += f'<div class="kpi"><span class="kn">{n}</span><b class="kv">{v}<small>{u}</small></b><div class="kd">{d}</div>{f"<div class=ks>{sp}</div>" if sp else ""}</div>'
p3 = f'''
{H("03", "한눈에 보기", f"지난 한 주({md(TW[0])} ~ {md(TW[-1])})를 그 전 주({md(PW[0])} ~ {md(PW[-1])})와 비교했습니다.")}
<div class="kpis">{kh}</div>
<div class="g2 mt16">
  <div class="card">
    <h3>누적 성과 (11.19 ~ 12.12)</h3>
    <div class="big3">
      <div><b>{CV_SUM}</b><span>조회수 합계</span></div>
      <div><b>{UV_SUM}</b><span>방문자 합계</span></div>
      <div><b>{R30}<small>/{NPUB}</small></b><span>블로그 검색 30위 안 글</span></div>
    </div>
    <div class="mt12">{stack100([("1~3위", RD_all[0], GREEN), ("4~10위", RD_all[1], NAVY), ("11~30위", RD_all[2], SKY), ("30위 밖", RD_all[3], "#dfe4ea")])}</div>
    {legend([("1~3위", GREEN), ("4~10위", NAVY), ("11~30위", SKY), ("30위 밖", "#dfe4ea")])}
  </div>
  <div class="card dark">
    <h3>지난 한 주 핵심</h3>
    <ul class="hl3">
      <li><b>조회수 {pct(cv_t, cv_p):+.0f}%</b><span>{cv_p}회 → {cv_t}회</span></li>
      <li><b>12.12 하루 {CV["2026-12-12"]}회</b><span>지금까지 가장 많은 날</span></li>
      <li><b>새 글이 1위</b><span>12.8 실손보험 글, 한 주 조회 {P_t.most_common(1)[0][1]}회</span></li>
      <li><b>병원 이름 검색 {BR_p}→{BR_t}회</b><span>"불당교정치과" 등이 들어간 검색어</span></li>
    </ul>
  </div>
</div>
<div class="card mt16">
  <h3>최근 14일 하루 조회수</h3>
  {two_weeks()}
</div>
'''
page(p3, 3, '한눈에 보기')

# 4. 지난 한 주 변화 ① 방문 ------------------------------------------
cmp_rows = [('조회수', cv_p, cv_t), ('방문자', uv_p, uv_t), ('유입 수', REF_p, REF_t), ('올린 글', len(posts_p), len(posts_t))]
cmp_svg_w = 300
def cmp_cols():
    w, h = 640, 250; n = len(cmp_rows); gw = w / n
    s = f'<svg viewBox="0 0 {w} {h}" class="ch">'
    for i, (lab, a, b) in enumerate(cmp_rows):
        mx = max(a, b) * 1.15; x = i * gw
        for j, (v, col) in enumerate(((a, SKY), (b, NAVY))):
            bh = (h - 70) * v / mx; bx = x + gw * .18 + j * gw * .33
            s += f'<rect x="{bx:.1f}" y="{h-44-bh:.1f}" width="{gw*.28:.1f}" height="{bh:.1f}" rx="5" fill="{col}"/>'
            s += f'<text x="{bx+gw*.14:.1f}" y="{h-50-bh:.1f}" font-size="13" font-weight="800" text-anchor="middle" fill="{DEEP if j else "#6f8aa6"}">{v}</text>'
        s += f'<text x="{x+gw/2:.1f}" y="{h-24}" font-size="13" font-weight="700" text-anchor="middle" fill="#344054">{lab}</text>'
        d = b - a
        dtxt = '같음' if d == 0 else f'{"▲" if d > 0 else "▼"} {abs(pct(b, a)):.0f}%'
        s += f'<text x="{x+gw/2:.1f}" y="{h-6}" font-size="11.5" font-weight="800" text-anchor="middle" fill="{GREEN if d > 0 else ("#8a93a0" if d == 0 else RED)}">{dtxt}</text>'
    return s + '</svg>'
downs = [f'{WD[dt(t).weekday()]}요일({md(t)})' for p, t in zip(PW, TW) if CV[t] < CV[p]]
down_note = (f'7일 중 {7-len(downs)}일이 늘었고, ' + ', '.join(downs) + '은 조금 줄었습니다.') if downs else '7일 모두 그 전 주보다 늘었습니다.'
wd_rows = ''.join(f'<div class="wdc"><span>{WD[dt(t).weekday()]}</span><b>{CV[t]}</b><em>{"+" if CV[t]-CV[p]>=0 else ""}{CV[t]-CV[p]}</em></div>' for p, t in zip(PW, TW))
p4 = f'''
{H("04", "지난 한 주 변화 ①  방문", f"연한 색은 그 전 주({md(PW[0])} ~ {md(PW[-1])}), 진한 색은 지난 한 주({md(TW[0])} ~ {md(TW[-1])})입니다.")}
<div class="card">
  <h3>그 전 주와 나란히 보기</h3>
  {legend([("그 전 주", SKY), ("지난 한 주", NAVY)])}
  {cmp_cols()}
</div>
<div class="card mt16">
  <h3>요일별 하루 조회수</h3>
  {legend([(f"그 전 주 ({md(PW[0])} ~ {md(PW[-1])})", SKY), (f"지난 한 주 ({md(TW[0])} ~ {md(TW[-1])})", NAVY)])}
  {week_overlay()}
  <div class="wd">{wd_rows}</div>
  <p class="note">위 숫자는 지난 한 주 요일별 조회수, 아래 숫자는 그 전 주 같은 요일과의 차이입니다. {down_note}</p>
</div>
'''
page(p4, 4, '지난 한 주 변화')

# 5. 지난 한 주 변화 ② 유입과 인기 글 --------------------------------
ref_rows = [(g, G_p[g], G_t[g]) for g in GROUPS if G_p[g] or G_t[g]]
tp = ''
for i, (u, c) in enumerate(P_t.most_common(6)):
    t, cd = T_t[u]; pr = rank_p.get(u)
    mv = '<span class="mv new">새로 진입</span>' if not pr else (f'<span class="mv up">▲ {pr-(i+1)}</span>' if pr > i + 1 else (f'<span class="mv dn">▼ {(i+1)-pr}</span>' if pr < i + 1 else '<span class="mv eq">그대로</span>'))
    mx = P_t.most_common(1)[0][1]
    tp += (f'<div class="tpr"><span class="tpn">{i+1}</span><div class="tpb"><p>{esc(t)}</p><span class="tpt"><b style="width:{c/mx*100:.0f}%"></b></span></div>'
           f'<span class="tpv"><b>{c}</b>회 {mv}</span></div>')
chips = ''.join(f'<span>{esc(q)}</span>' for q in new_q)
p5 = f'''
{H("05", "지난 한 주 변화 ②  유입과 인기 글")}
<div class="g2">
  <div class="card">
    <h3>어디서 들어왔나</h3>
    {legend([("그 전 주", SKY), ("지난 한 주", NAVY)])}
    {pair_bars(ref_rows, lw=128)}
    <div class="mini2">
      <div><span>검색 유입 비율</span><b>{SS_p:.1f}% → {SS_t:.1f}%</b></div>
      <div><span>병원 이름 검색</span><b>{BR_p} → {BR_t}회</b></div>
    </div>
  </div>
  <div class="card">
    <h3>지난 한 주 새로 보인 검색어</h3>
    <p class="cap">그 전 주 통계에는 없던 검색어입니다(네이버가 날마다 보여 주는 상위 검색어 기준).</p>
    <div class="chips">{chips}</div>
  </div>
</div>
<div class="card mt16">
  <h3>지난 한 주 많이 읽힌 글</h3>
  <p class="cap">오른쪽 표시는 그 전 주 순위와 비교한 변화입니다.</p>
  <div class="tp">{tp}</div>
</div>
<div class="g2 mt16">
  <div class="card">
    <h3>지난 한 주 올린 글 {len(posts_t)}편, 지금 순위</h3>
    <div class="dn-row">{donut([("1~3위", rdist(posts_t)[0], GREEN), ("4~10위", rdist(posts_t)[1], NAVY), ("11~30위", rdist(posts_t)[2], SKY), ("30위 밖", rdist(posts_t)[3], "#dfe4ea")], 130, 22, f"{len(posts_t)-rdist(posts_t)[3]}편", "30위 안")}
    <div class="dn-lg">{"".join(f'<div><i style="background:{c}"></i><span>{n}</span><b>{v}편</b></div>' for (n, c), v in zip((("1~3위", GREEN), ("4~10위", NAVY), ("11~30위", SKY), ("30위 밖", "#dfe4ea")), rdist(posts_t)))}</div></div>
  </div>
  <div class="card">
    <h3>지난 한 주 1위에 오른 글</h3>
    <div class="chips g">{"".join(f'<span>{esc(p["main"])}</span>' for p in posts_t if p["rank"] == 1)}</div>
    <p class="note">글마다 정한 대표 검색어로 블로그 탭을 검색했을 때 1위인 글의 검색어입니다(12.13 밤 확인).</p>
  </div>
</div>
'''
page(p5, 5, '지난 한 주 변화')

def cum_chart(w=690, h=170):
    Lp, R, T, Bt = 36, 36, 14, 24
    cc = []; acc = 0
    for d in days: acc += CV[d]; cc.append(acc)
    pc = [sum(1 for p in pub if p['iso'] <= d) for d in days]
    n = len(days); step = (w - Lp - R) / (n - 1)
    mx1 = 1000; mx2 = 80
    Y1 = lambda v: T + (h - T - Bt) * (1 - v / mx1); Y2 = lambda v: T + (h - T - Bt) * (1 - v / mx2)
    s = f'<svg viewBox="0 0 {w} {h}" class="ch">'
    for g in (0, 250, 500, 750, 1000):
        s += f'<line x1="{Lp}" x2="{w-R}" y1="{Y1(g):.1f}" y2="{Y1(g):.1f}" stroke="#eef1f4"/><text x="{Lp-6}" y="{Y1(g)+4:.1f}" font-size="10" text-anchor="end" fill="#8a93a0">{g}</text>'
        s += f'<text x="{w-R+6}" y="{Y1(g)+4:.1f}" font-size="10" fill="{GREEN}">{int(g/mx1*mx2)}</text>'
    pts = [(Lp + i * step, Y1(v)) for i, v in enumerate(cc)]
    s += f'<path d="M{pts[0][0]:.1f},{h-Bt} ' + ' '.join(f'L{a:.1f},{b:.1f}' for a, b in pts) + f' L{pts[-1][0]:.1f},{h-Bt} Z" fill="{NAVY}" opacity=".12"/>'
    s += f'<polyline fill="none" stroke="{NAVY}" stroke-width="2.4" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"/>'
    p2 = [(Lp + i * step, Y2(v)) for i, v in enumerate(pc)]
    s += f'<polyline fill="none" stroke="{LIME}" stroke-width="2.2" stroke-dasharray="5 3" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in p2)}"/>'
    s += f'<text x="{pts[-1][0]-4:.1f}" y="{pts[-1][1]-8:.1f}" font-size="12" font-weight="800" text-anchor="end" fill="{DEEP}">{cc[-1]}회</text>'
    s += f'<text x="{p2[-1][0]-4:.1f}" y="{p2[-1][1]+16:.1f}" font-size="11.5" font-weight="800" text-anchor="end" fill="{GREEN}">{pc[-1]}편</text>'
    for i, d in enumerate(days):
        if i % 4 == 0 or i == n - 1:
            s += f'<text x="{Lp+i*step:.1f}" y="{h-6}" font-size="10" text-anchor="middle" fill="#6b7480">{md(d)}</text>'
    return s + '</svg>'

# 6. 한 달 흐름 ---------------------------------------------------
WK = [('1주차', '11.19~25', '2026-11-19', '2026-11-25'), ('2주차', '11.26~12.2', '2026-11-26', '2026-12-02'),
      ('3주차', '12.3~9', '2026-12-03', '2026-12-09'), ('4주차', '12.10~12', '2026-12-10', '2026-12-12')]
wavg = [round(sum(CV[d] for d in rng(s, e)) / len(rng(s, e)), 1) for _, _, s, e in WK]
wuv = [round(sum(UV[d] for d in rng(s, e)) / len(rng(s, e)), 1) for _, _, s, e in WK]
p6 = f'''
{H("06", "한 달 흐름", "첫 글을 올린 11월 19일부터 날마다의 조회수와 방문자 수입니다.")}
<div class="card">
  <h3>일별 조회수와 방문자 수</h3>
  {legend([("조회수", NAVY), ("방문자 수", LIME), (f"12.13 집계 중 ({CFG['today_time']} 기준 {CFG['today_cv']}회)", "#fff")])}
  {daily_chart()}
</div>
<div class="g2 mt16">
  <div class="card">
    <h3>주차별 하루 평균 조회수</h3>
    {week_cols(wavg, [w[0] for w in WK], [w[1] for w in WK])}
  </div>
  <div class="card">
    <h3>주차별 하루 평균 방문자</h3>
    {week_cols(wuv, [w[0] for w in WK], [w[1] for w in WK], color=GREEN)}
  </div>
</div>
<div class="card mt16">
  <h3>쌓인 글과 누적 조회수</h3>
  {legend([("누적 조회수", NAVY), ("공개된 글 수", LIME)])}
  {cum_chart()}
</div>
<div class="callout mt16"><b>{wavg[0]} → {wavg[-1]}</b><span>첫 주 하루 평균 조회수가 4주차에 약 {wavg[-1]/wavg[0]:.1f}배가 됐습니다. 4주차는 집계가 끝난 12.10 ~ 12.12 사흘 값입니다.</span></div>
'''
page(p6, 6, '한 달 흐름')

# 7. 누가, 어디서 --------------------------------------------------
pal = [NAVY, '#3d7fb8', GREEN, SKY, LIME, '#c9d2dc']
gsegs = [(g, G_all[g], pal[i]) for i, g in enumerate(GROUPS)]
p7 = f'''
{H("07", "누가, 어디서 왔나", f"11.19 ~ 12.12 유입 {REF_all}회, 연령을 알 수 있는 조회 {DEMO_T}회 기준입니다.")}
<div class="g2">
  <div class="card">
    <h3>유입 경로</h3>
    <div class="dn-row">{donut(gsegs, 140, 24, f"{SS_all:.0f}%", "검색 유입")}
      <div class="dn-lg">{"".join(f'<div><i style="background:{c}"></i><span>{esc(n)}</span><b>{v}</b></div>' for n, v, c in gsegs)}</div></div>
  </div>
  <div class="card">
    <h3>성별과 기기</h3>
    <div class="dn2">
      <div>{donut([("여성", round(F_P), NAVY), ("남성", 100-round(F_P), SKY)], 130, 22, f"{F_P:.0f}%", "여성")}<p>여성 {F_P:.0f}%, 남성 {100-F_P:.0f}%</p></div>
      <div>{donut([("모바일", round(MOB_P), GREEN), ("PC", 100-round(MOB_P), "#cfe3bb")], 130, 22, f"{MOB_P:.0f}%", "휴대폰")}<p>휴대폰 {MOB_P:.0f}%, PC {100-MOB_P:.0f}%</p></div>
    </div>
  </div>
</div>
<div class="card mt16">
  <h3>연령대</h3>
  {hbars([(a, v) for a, v in AGE], color=GREEN, unit='%', lw=70, fmt='{:.1f}')}
  <div class="mini2 mt12"><div><span>19 ~ 39세</span><b>{sum(v for a, v in AGE[2:6]):.0f}%</b></div><div><span>40 ~ 54세</span><b>{sum(v for a, v in AGE[6:9]):.0f}%</b></div></div>
</div>
<div class="card mt16">
  <h3>한 달 동안 자주 들어온 검색어</h3>
  <p class="cap">네이버 통계가 날마다 보여 주는 상위 검색어를 모아 많이 나온 순서로 골랐습니다.</p>
  <div class="chips">{"".join(f'<span>{esc(q)} <b>{c}</b></span>' for q, c in [x for x in Q_all.most_common(40) if len(x[0].replace(' ', '')) >= 3][:18])}</div>
</div>
'''
page(p7, 7, '누가, 어디서')

# 8. 검색 노출 ------------------------------------------------------
expo_rows = []
for d, kw, ln in EXPO:
    r = own_rank(kw, ln); ex = [x for x, l in R22[kw]['tab_hits'] if l != ln]
    expo_rows.append((f'{kw}', r, ex, bool(R22[kw]['int_hits'])))
extra_rows = []
for kw in EXTRA:
    hits = [x for x, _ in R22[kw]['tab_hits']]
    extra_rows.append((kw, min(hits) if hits else None, sorted(hits)[1:], bool(R22[kw]['int_hits'])))
p8 = f'''
{H("08", "검색 노출", f"{CFG['rank_time']}, 로그인하지 않은 상태로 네이버 블로그 탭 1 ~ 30위를 확인했습니다.")}
<div class="card">
  <h3>지역 검색어 글 8편의 순위</h3>
  {legend([("그 글의 순위", NAVY), ("1~3위", GREEN), ("함께 뜬 우리 다른 글", "#fff")])}
  {rank_dots(expo_rows)}
</div>
<div class="card mt16">
  <h3>병원을 찾는 넓은 검색어</h3>
  {rank_dots(extra_rows)}
</div>
<div class="g2 mt16 nar">
  <div class="callout"><b>기준선</b><span>이번 측정이 첫 기록입니다. 다음 보고서부터 같은 검색어의 순위가 한 주 동안 몇 칸 움직였는지 화살표로 보여 드립니다.</span></div>
  <div class="callout"><b>{R1}편 1위</b><span>공개 글 {NPUB}편 중 {R30}편이 글마다 정한 대표 검색어로 30위 안에 있습니다.</span></div>
</div>
'''
page(p8, 8, '검색 노출')

# 9. 올린 글 -------------------------------------------------------
coh_h = ''
for n, d4 in COHD:
    coh_h += f'<div class="coh"><span class="cl">{n}</span>{stack100([("1~3위", d4[0], GREEN), ("4~10위", d4[1], NAVY), ("11~30위", d4[2], SKY), ("30위 밖", d4[3], "#dfe4ea")], 22)}<span class="cn">{sum(d4)}편</span></div>'
p9 = f'''
{H("09", "올린 글", "아침 7시, 오전 10시 30분, 오후 4시에 하루 세 편씩 올라갑니다.")}
<div class="g2">
  <div class="card">
    <h3>메뉴별</h3>
    {hbars(sorted(cat_c.items(), key=lambda x: -x[1]), color=NAVY, unit='편', lw=110)}
    <h3 class="mt16">주제별</h3>
    {hbars(top_c.most_common(), color=GREEN, unit='편', lw=110)}
  </div>
  <div class="card">
    <h3>한 달 동안 많이 읽힌 글</h3>
    {hbars([(T_all[u][0].split(",")[0].split("?")[0][:13], c) for u, c in P_all.most_common(10)], color=NAVY, unit='회', lw=128)}
  </div>
</div>
<div class="card mt16">
  <h3>올린 주에 따라 본 지금 순위</h3>
  <p class="cap">글마다 정한 대표 검색어로 블로그 탭을 검색해 12.13 밤에 확인한 순위입니다.</p>
  {coh_h}
  {legend([("1~3위", GREEN), ("4~10위", NAVY), ("11~30위", SKY), ("30위 밖", "#dfe4ea")])}
</div>
<div class="callout mt16"><b>{sum(d4[0]+d4[1] for _, d4 in COHD[1:])}/{sum(sum(d4) for _, d4 in COHD[1:])}편</b><span>11월 26일 이후 올린 글 가운데 대표 검색어로 10위 안에 든 글입니다. 첫 주 글({COHD[0][0]})은 {COHD[0][1][0]+COHD[0][1][1]}편이었습니다.</span></div>
<div class="covers mt16">{"".join(f'<img src="{IMG[k]}" alt="">' for k in ("cov0", "cov1", "cov2", "cov3"))}</div>
'''
page(p9, 9, '올린 글')

# 10. 운영과 품질 관리 --------------------------------------------
tl = [('11.19', '블로그 시작', '원장님 유튜브와 홈페이지 내용으로 글쓰기'),
      ('11.20', '블로그 정비', '이름, 소개글, 메뉴 3개'),
      ('11.23', '병원 사진 선별', '267장 중 46장 사용'),
      ('11.24', '주간 예약 시작', '매주 21편 미리 예약'),
      ('12.2', '지역 검색어 글', '천안, 아산, 탕정, 배방'),
      ('12.12', '포스팅 표준 적용', '12.16 글부터'),
      ('12.13', '사진 전체 점검', '맞지 않는 사진 정리')]
tlh = ''.join(f'<div class="tli"><span class="tld">{d}</span><span class="tlo"></span><b>{t}</b><em>{s}</em></div>' for d, t, s in tl)
qn = [('0개', '예약 30편 사이 서로 같은 문장'), ('0개', '20자 이상 같은 문장 조각'), ('72장', '본문과 맞지 않아 정리한 사진'), ('5장', '글 한 편 사진 상한')]
p10 = f'''
{H("10", "운영과 품질 관리", "원장님 병원의 이름으로 나가는 글이 정확하고 믿을 만하도록 한 일입니다.")}
<div class="card">
  <h3>한 달 동안 한 일</h3>
  <div class="tl">{tlh}</div>
</div>
<div class="qn mt16">{"".join(f'<div><b>{a}</b><span>{b}</span></div>' for a, b in qn)}</div>
<div class="g2 mt16">
  <div class="card">
    <h3>글마다 올리기 전에 검사하는 것</h3>
    <div class="chk">
      <span>과장, 비교 표현</span><span>치료 결과 장담</span><span>치료 후기</span><span>가격 표시</span><span>"치과교정과 전문의" 법적 명칭</span><span>근거 자료 기록</span>
    </div>
  </div>
  <div class="card">
    <h3>근거로 쓰는 자료</h3>
    <div class="chk">
      <span>원장님 유튜브 영상</span><span>병원 홈페이지</span><span>대한치과교정학회</span><span>공공기관 자료</span><span>국세청, 식약처 안내</span>
    </div>
  </div>
</div>
<div class="card mt16">
  <h3>글 한 편이 올라가기까지 (12.16 글부터 적용하는 표준)</h3>
  <div class="flow">{"".join(f'<div><span>{i+1}</span><b>{a}</b><em>{b}</em></div>' for i, (a, b) in enumerate([("상위 글 읽기", "같은 검색어 상위 글 먼저 확인"), ("근거 모으기", "학회, 공공기관 자료"), ("글쓰기", "원장님 말씀은 영상 그대로"), ("법 검사", "의료광고법 자동 검사"), ("겹침 검사", "다른 글과 같은 문장 0개"), ("예약과 기록", "근거, 검사 결과, 시각 기록")]))}</div>
</div>
<p class="note">사진 정리: 11.29 ~ 12.15 글 47편에서 1장씩, 11.19 ~ 11.28 글 21편에서 25장. 앞으로는 장면을 직접 보고 앞뒤 문단과 같은 내용일 때만 넣습니다.</p>
'''
page(p10, 10, '운영과 품질 관리')

# 11. 다음 주 계획 ------------------------------------------------
SCHED = [('12.14', ['부정교합 종류, 탕정', '교정 중 커피·탄산', '교정 중 흡연'], 0),
         ('12.15', ['매복치 교정', '교정 장치와 MRI', '새해 교정 준비'], None),
         ('12.16', ['덧니교정, 배방', '치아 이동 원리', '아동치과주치의'], 0),
         ('12.17', ['교정 6단계, 천안', '교정 고무줄', '홈메우기 보험'], 0),
         ('12.18', ['비발치교정, 아산', '교정용 왁스', '부정교합 학생 비율'], 0),
         ('12.19', ['돌출입교정, 탕정', '왜소치', '겨울방학 교정 일정'], 0),
         ('12.20', ['유지장치 관리, 천안', '임신 중 교정', '공연과 교정 장치'], 0),
         ('12.21', ['앞니부분교정, 아산', '선천 결손치', '손가락 빨기 습관'], 0),
         ('12.22', ['설측교정, 천안', '과잉치', '해외직구 셀프 교정기'], 0)]
cal = '<div class="cal">'
cal += '<div class="cr"><span class="cs"></span>' + ''.join(f'<span class="cd"><b>{d}</b><em>{WD[dt("2026-12-%02d" % int(d.split(".")[1])).weekday()]}</em></span>' for d, _, _ in SCHED) + '</div>'
for si, (sl, cname, col) in enumerate((('07:00', '교정 고민 해결', NAVY), ('10:30', '교정 상식 O/X', GREEN), ('16:00', '이슈로 보는 교정', '#3d7fb8'))):
    cal += f'<div class="cr"><span class="cs"><b>{sl}</b><em>{cname}</em></span>'
    for d, items, ex in SCHED:
        isx = (si == 0 and ex == 0)
        cal += f'<span class="cc" style="--c:{col}">{"<i>노출</i>" if isx else ""}{esc(items[si])}</span>'
    cal += '</div>'
cal += '</div>'
plan = [('12.23', '성인교정', '탕정'), ('12.24', '치아교정', '천안'), ('12.25', '교정치과', '아산'), ('12.26', '투명교정', '배방'),
        ('12.27', '돌출입교정', '천안'), ('12.28', '어린이교정', '아산'), ('12.29', '앞니부분교정', '탕정')]
ask = [('교정용 미니스크류', '지금도 쓰시는지'), ('저작기능장애 진단서', '문의 오면 어떻게 안내하시는지'), ('교정 비용 안내', '포함 범위와 환불 안내 문구'),
       ('새 사진', '상담실, 장비, 대기 공간 등'), ('사진 속 인물', '남색 진료복 의사 사진이 원장님인지'), ('로고와 예약 주소', '큰 로고 파일, 네이버 예약 주소')]
p11 = f'''
{H("11", "다음 주 계획과 부탁드릴 것", "12월 22일까지 27편이 예약되어 있습니다. 매주 토요일 밤 다음 주 21편을 이어서 예약합니다.")}
<div class="card">
  <h3>예약된 글 (12.14 ~ 12.22)</h3>
  {cal}
  <p class="note">"노출" 표시 글은 지역명과 진료 이름을 함께 넣어 검색 노출을 노리는 글입니다.</p>
</div>
<div class="card mt16">
  <h3>그다음 주 노출 글 검색어 (12.23 ~ 12.29)</h3>
  <div class="plan">{"".join(f'<div><span>{d}</span><b>{k}</b><em>{r}</em></div>' for d, k, r in plan)}</div>
</div>
<div class="card mt16 tone">
  <h3>원장님께 부탁드릴 것</h3>
  <div class="ask">{"".join(f'<div><span class="an">{i+1}</span><b>{a}</b><em>{b}</em></div>' for i, (a, b) in enumerate(ask))}</div>
</div>
'''
page(p11, 11, '다음 주 계획')

# 12~13. 부록 -----------------------------------------------------
def rb(r):
    if not r: return '<span class="rb none">30위 밖</span>'
    c = 'top' if r <= 3 else ('mid' if r <= 10 else 'low')
    return f'<span class="rb {c}">{r}위</span>'
half = (NPUB + 1) // 2
for k, chunk in enumerate((pub[:half], pub[half:])):
    rows = ''.join(f'<tr><td class="c nw">{md(p["iso"])}</td><td>{esc(p["title"])}</td><td class="nw sm">{CAT[p["cat"]]}</td><td class="c">{rb(p["rank"])}</td></tr>' for p in chunk)
    body = H("부록", f"공개된 글 전체 목록 ({NPUB}편)", "순위 = 그 글의 대표 검색어로 블로그 탭을 검색했을 때의 순위(12.13 밤 확인)") if k == 0 else '<div class="sh"><span class="no">부록</span><h2 class="sm2">전체 글 목록 이어서</h2></div>'
    body += f'<table class="ap"><thead><tr><th class="c">날짜</th><th>제목</th><th>메뉴</th><th class="c">순위</th></tr></thead><tbody>{rows}</tbody></table>'
    page(body, 12 + k, '부록')

# ------------------------------------------------------------------ 출력
NP = len(PAGES)
CSS = open(B + '/style.css', encoding='utf-8').read()
doc = f'''<!doctype html>
<html lang="ko"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow, noarchive"><meta name="googlebot" content="noindex, nofollow">
<title>{esc(CFG["client"])} 블로그 운영 보고서 {CFG["issue"]} ({CFG["period"][0].replace("-", ".")} ~ {md(CFG["period"][1])})</title>
<meta property="og:title" content="{esc(CFG["client"])} 블로그 운영 보고서 {CFG["issue"]}">
<meta property="og:description" content="{CFG["kind"]}">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">
<style>{CSS}</style></head>
<body><main class="doc">{"".join(PAGES).replace(TOTAL, f"{NP:02d}")}</main>
<script>
function fit(){{var w=document.documentElement.clientWidth;var s=Math.min(1,(w-24)/794);document.querySelectorAll('.page').forEach(function(p){{p.style.zoom=s<1?s:'';}});}}
window.addEventListener('resize',fit);fit();
</script>
</body></html>'''
open(OUT + '/index.html', 'w', encoding='utf-8').write(doc)
print('pages', NP, 'bytes', len(doc))
print('week', cv_p, cv_t, uv_p, uv_t, REF_p, REF_t, f'{SS_p:.1f} {SS_t:.1f}', PL_p, PL_t, 'brand', BR_p, BR_t, 'posts', len(posts_p), len(posts_t))
print('coh', COHD, 'R1', R1, 'R30', R30, 'wavg', wavg, wuv)
print('top_t', [(T_t[u][0][:20], c, rank_p.get(u)) for u, c in P_t.most_common(6)])
print('newq', new_q)
print('G_all', dict(G_all), REF_all)
