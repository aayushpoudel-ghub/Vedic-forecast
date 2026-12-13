"""Astrology against numerology on a shared vocabulary of themes and tones.

Shared themes: start, waiting, partnership, communication, work, change, home,
learning, inward, money, ending.  Tone: +1 favourable, 0 mixed, -1 difficult.

Astrology side (rule-based, from the engine):
  timers   Vimshottari sub-sub-period lord and Yogini sub-sub-period lord: the houses
           they rule and occupy, counted from the ascendant
  events   slow planets (Jupiter, Saturn, Rahu, Ketu) and Mars changing sign in the
           period: the house they enter
  tone     the engine's own scores (overall and money) averaged over the period
Numerology side: personal day, month or year number (numerology_reading.THEMES, TONE).

Verdict: 'agree' (a shared theme and tones not opposite), 'partly' (a shared theme
with opposite tones, or no shared theme but the same non-zero tone), 'differ' otherwise.
"""
import calendar
from collections import Counter
from datetime import date, datetime, timedelta

import swisseph as swe

import daily
import numerology_reading as nr
import yogini

HOUSE_THEMES = {1: ['start'], 2: ['money'], 3: ['communication'], 4: ['home'], 5: ['learning'],
                6: ['work'], 7: ['partnership'], 8: ['change', 'inward'], 9: ['learning', 'change'],
                10: ['work'], 11: ['money'], 12: ['ending', 'inward']}
RULERS = daily.RULERS
# Jaimini karakas (seven-scheme): the career indicator and the spouse indicator add a theme
KARAKA_THEMES = {'AmK': ['work'], 'DK': ['partnership']}
# Yogini names with a classical meaning beyond their planet: the "wandering bee" and "crisis"
YOGINI_NAME_THEMES = {'Bhramari': ['change'], 'Sankata': ['change']}
SLOW = {'Jupiter': swe.JUPITER, 'Saturn': swe.SATURN, 'Rahu': swe.MEAN_NODE, 'Mars': swe.MARS}
F = swe.FLG_SWIEPH | swe.FLG_SIDEREAL
swe.set_sid_mode(swe.SIDM_LAHIRI)


def _karakas(chart):
    P = chart['planets']
    order = sorted(['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn'], key=lambda p: -(P[p]['lon'] % 30))
    return dict(zip(['AK', 'AmK', 'BK', 'MK', 'PK', 'GK', 'DK'], order))


def _lord_themes(chart, lord, weight, acc):
    asc = chart['ascendant']['sign_idx']
    for role, planet in _karakas(chart).items():
        if planet == lord:
            for t in KARAKA_THEMES.get(role, []):
                acc[t] += weight
    if lord not in ('Rahu', 'Ketu'):
        for h in range(1, 13):
            if RULERS[(asc + h - 1) % 12] == lord:
                for t in HOUSE_THEMES[h]:
                    acc[t] += weight
    h = chart['planets'][lord]['house']
    for t in HOUSE_THEMES[h]:
        acc[t] += weight


def _sign(pid, d, node_flip=False):
    lon = swe.calc_ut(swe.julday(d.year, d.month, d.day, 12), pid, F)[0][0]
    if node_flip:
        lon = (lon + 180) % 360
    return int(lon // 30)


def _ingresses(start, end):
    """(planet, sign_idx, date) for sign changes of slow planets and Mars between two dates."""
    out = []
    bodies = [(k, v, False) for k, v in SLOW.items()] + [('Ketu', swe.MEAN_NODE, True)]
    for name, pid, flip in bodies:
        d = start - timedelta(days=1); prev = _sign(pid, d, flip)
        while d < end:
            d += timedelta(days=1)
            s = _sign(pid, d, flip)
            if s != prev:
                out.append((name, s, d)); prev = s
    return out


def _tone_from_scores(overall, money):
    """Engine averages: overall raw and the money index (3 = neutral)."""
    o = 3 + overall * 0.55
    score = (o - 3) + (money - 3)
    return 1 if score > 0.35 else -1 if score < -0.35 else 0


def astro_period(chart, start, end, sample_days=None):
    """Astrology themes and tone for start <= d < end."""
    moon = chart['planets']['Moon']['lon']; asc_lon = chart['ascendant']['lon']
    md = chart.get('current_mahadasha', 'Jupiter')
    acc = Counter(); drivers = []
    days = []
    d = start
    while d < end:
        days.append(d); d += timedelta(days=1)
    sample = sample_days or days[::max(1, len(days) // 4)]
    seen = set()
    for d in sample:
        dt = datetime(d.year, d.month, d.day, 12)
        _, ad, pd = daily._levels(chart, dt, md)
        yl = yogini.running(moon, chart['birth_local'], dt) if 'birth_local' in chart else ()
        for lord, w, tag in [(pd, 1.0, 'Vimshottari sub-sub-period'),
                             (yogini.lord_of(yl[2]) if len(yl) > 2 else None, 0.7, 'Yogini sub-sub-period')]:
            if lord and (lord, tag) not in seen:
                seen.add((lord, tag)); drivers.append(f"{tag}: {lord}")
                _lord_themes(chart, lord, w, acc)
        if len(yl) > 1 and ('yname', yl[1]) not in seen:
            seen.add(('yname', yl[1]))
            for t in YOGINI_NAME_THEMES.get(yl[1], []):
                acc[t] += 0.7; drivers.append(f"Yogini sub-period {yl[1]}")
    asc = chart['ascendant']['sign_idx']
    for name, s, when in _ingresses(start, end):
        h = (s - asc) % 12 + 1
        w = 1.0 if name in ('Jupiter', 'Saturn') else 0.6
        for t in HOUSE_THEMES[h]:
            acc[t] += w
        drivers.append(f"{name} enters house {h} on {when.isoformat()}")
    av = daily._chart_av(chart)
    tot_o = tot_m = tot_w = 0
    scored = days if len(days) <= 62 else days[::5]   # a year is sampled every fifth day
    per_day = []
    for d in scored:
        dt = datetime(d.year, d.month, d.day)
        m_, a_, p_ = daily._levels(chart, dt, md)
        r = daily.compute_day(moon, m_, dt, a_, asc_lon, p_, av)
        tot_o += r['overall']; tot_m += r['money']; tot_w += r['work']
        per_day.append((r['overall'], d))
    overall = tot_o / len(scored); money = 3 + tot_m / len(scored) * daily.MONEY_SPREAD
    work = tot_w / len(scored)
    ranked = sorted(per_day, key=lambda x: -x[0])
    best = sorted(d.day for _, d in ranked[:3]) if len(days) <= 62 else []
    hard = sorted(d.day for _, d in ranked[-3:]) if len(days) <= 62 else []
    # the engine's own area scores: a clearly strong work or money period adds that theme
    if work > 0.3:
        acc['work'] += 1.0; drivers.append('engine work score high')
    if money > 3.5:
        acc['money'] += 1.0; drivers.append('engine money index high')
    top = [t for t, _ in acc.most_common(3)]
    return {'themes': top, 'weights': dict(acc), 'tone': _tone_from_scores(overall, money),
            'overall': round(overall, 3), 'money_index': round(money, 2), 'work': round(work, 3), 'drivers': drivers,
            'best_days': best, 'hard_days': hard}


def verdict(astro, num_themes, num_tone, year_themes=()):
    """Weighted verdict. astro: astro_period() result (or a dict with 'weights' and 'tone').
    match = the astrology weight share of the best numerology theme (year themes count half).
    Thresholds set on 13 Dec 2026 against the one-year forecast document (see VALIDATION)."""
    w = astro.get('weights') or {t: 1 for t in astro['themes']}
    tot = sum(w.values()) or 1
    share = {t: w.get(t, 0) / tot for t in set(num_themes) | set(year_themes)}
    m = max([share[t] for t in num_themes] + [0.5 * share[t] for t in year_themes] + [0])
    shared = sorted(t for t in share if share[t] >= 0.08)
    a_tone = astro['tone']
    opposite = a_tone * num_tone < 0
    same_strong = a_tone == num_tone != 0
    if (m >= 0.12 and not opposite) or (same_strong and m >= 0.08):
        v = 'agree'
    elif m >= 0.08 or same_strong or m >= 0.12:
        v = 'partly'
    else:
        v = 'differ'
    return v, shared, round(m, 2)


VALIDATION = """Tested against the 14 monthly verdicts in the one-year forecast document (Nov 2026 to Dec 2027):
first version (top-3 themes, month only): 6 of 14 exact, 10 within one step;
this version (weighted shares, month read inside its year): 9 of 14 exact, 14 within one step.
The thresholds were chosen on the same 14 months, so the second score is optimistic."""


THEME_WORDS = {'start': 'new beginnings', 'waiting': 'patience', 'partnership': 'partnerships',
               'communication': 'communication', 'work': 'work', 'change': 'change',
               'home': 'home life', 'learning': 'learning', 'inward': 'reflection',
               'money': 'money', 'ending': 'endings'}
TONE_WORDS = {1: 'an upbeat', 0: 'a mixed', -1: 'a demanding'}
VERDICT_WORDS = {'agree': 'Both agree', 'partly': 'Partly agree', 'differ': 'They differ'}


def _words(themes):
    w = [THEME_WORDS[t] for t in themes]
    return w[0] if len(w) == 1 else ', '.join(w[:-1]) + ' and ' + w[-1]


def summary(astro_themes, astro_tone, num_themes, num_tone, verdict_, shared, period):
    """Three short lines: what both say, and what each system points to on its own."""
    a_only = [t for t in astro_themes if t not in shared]
    n_only = [t for t in num_themes if t not in shared]
    same_tone = astro_tone == num_tone
    if shared:
        both = f"Both point to {_words(shared)}."
        if same_tone:
            both += f" Both see {TONE_WORDS[astro_tone]} {period}."
        elif astro_tone * num_tone < 0:
            both += f" The mood differs: astrology sees {TONE_WORDS[astro_tone]} {period}, numerology {TONE_WORDS[num_tone]} one."
    elif same_tone and astro_tone != 0:
        both = f"They point to different things, but both see {TONE_WORDS[astro_tone]} {period}."
    elif astro_tone * num_tone < 0:
        both = f"They point to different things, and the mood differs too: astrology sees {TONE_WORDS[astro_tone]} {period}, numerology {TONE_WORDS[num_tone]} one."
    else:
        both = "They point to different things this time, so each shows a different side."
    lead = 'Also points to' if shared else 'Points to'
    return {'title': VERDICT_WORDS[verdict_], 'both': both,
            'astro_adds': f"{lead} {_words(a_only)}." if a_only else '',
            'num_adds': f"{lead} {_words(n_only)}." if n_only else ''}


def compare_month(chart, born, year, month):
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    a = astro_period(chart, start, end)
    nm = nr.month_reading(born, date(year, month, 15))
    ny = nr.year_reading(born, date(year, month, 15))
    nm = dict(nm, year_number=ny['number'], year_themes=ny['themes'])
    # the month is read inside its personal year: the year's themes count at half weight
    v, shared, m = verdict(a, nm['themes'], nm['tone'], ny['themes'])
    shown = [t for t in shared if t in a['themes'] or t in nm['themes']] or shared
    return {'month': f"{year}-{month:02d}", 'astro': a, 'numerology': nm, 'verdict': v, 'shared': shared, 'match': m,
            'summary': summary(a['themes'], a['tone'], nm['themes'], nm['tone'], v, shown, 'month')}


def compare_year(chart, born, on):
    ny = nr.year_reading(born, on)
    start = date.fromisoformat(ny['from']); end = date.fromisoformat(ny['to']) + timedelta(days=1)
    a = astro_period(chart, start, end, sample_days=[start + timedelta(days=k) for k in range(0, 365, 30)])
    v, shared, m = verdict(a, ny['themes'], ny['tone'])
    shown = [t for t in shared if t in a['themes'] or t in ny['themes']] or shared
    return {'summary': summary(a['themes'], a['tone'], ny['themes'], ny['tone'], v, shown, 'year'), 'match': m, 'from': ny['from'], 'to': ny['to'], 'astro': a, 'numerology': ny, 'verdict': v, 'shared': shared}


def compare_day(chart, born, on):
    dt = datetime(on.year, on.month, on.day, 12)
    r = daily.daily_reading(chart['planets']['Moon']['lon'], chart['ascendant']['lon'],
                            chart.get('current_mahadasha', 'Jupiter'), dt, chart)
    moon_t = swe.calc_ut(swe.julday(on.year, on.month, on.day, 12), swe.MOON, F)[0][0]
    h = (int(moon_t // 30) - chart['ascendant']['sign_idx']) % 12 + 1
    w = Counter({t: 1.0 for t in HOUSE_THEMES[h]})          # the Moon's house today
    for key, theme in (('work_stars', 'work'), ('money_stars', 'money'), ('love_stars', 'partnership')):
        if r[key] >= 4:
            w[theme] += 1.0                                    # the engine's strongest areas today
    if r['mood_stars'] <= 2:
        w['inward'] += 0.7
    themes = [t for t, _ in w.most_common(3)]
    tone = 1 if r['stars'] >= 4 else -1 if r['stars'] <= 2 else 0
    nd = nr.day_reading(born, on)
    v, shared, m = verdict({'themes': themes, 'weights': dict(w), 'tone': tone}, nd['themes'], nd['tone'])
    return {'summary': summary(themes, tone, nd['themes'], nd['tone'], v, shared, 'day'), 'date': on.isoformat(), 'astro': {'themes': themes, 'tone': tone, 'stars': r['stars']},
            'numerology': nd, 'verdict': v, 'shared': shared}
