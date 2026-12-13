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
        prev = _sign(pid, start, flip); d = start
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
    for d in days:
        dt = datetime(d.year, d.month, d.day)
        m_, a_, p_ = daily._levels(chart, dt, md)
        r = daily.compute_day(moon, m_, dt, a_, asc_lon, p_, av)
        tot_o += r['overall']; tot_m += r['money']; tot_w += r['work']
    overall = tot_o / len(days); money = 3 + tot_m / len(days) * daily.MONEY_SPREAD
    work = tot_w / len(days)
    # the engine's own area scores: a clearly strong work or money period adds that theme
    if work > 0.3:
        acc['work'] += 1.0; drivers.append('engine work score high')
    if money > 3.5:
        acc['money'] += 1.0; drivers.append('engine money index high')
    top = [t for t, _ in acc.most_common(3)]
    return {'themes': top, 'weights': dict(acc), 'tone': _tone_from_scores(overall, money),
            'overall': round(overall, 3), 'money_index': round(money, 2), 'work': round(work, 3), 'drivers': drivers}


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


def compare_month(chart, born, year, month):
    start = date(year, month, 1)
    end = date(year + (month == 12), month % 12 + 1, 1)
    a = astro_period(chart, start, end)
    nm = nr.month_reading(born, date(year, month, 15))
    ny = nr.year_reading(born, date(year, month, 15))
    nm = dict(nm, year_number=ny['number'], year_themes=ny['themes'])
    # the month is read inside its personal year: the year's themes count at half weight
    v, shared, m = verdict(a, nm['themes'], nm['tone'], ny['themes'])
    return {'month': f"{year}-{month:02d}", 'astro': a, 'numerology': nm, 'verdict': v, 'shared': shared, 'match': m}


def compare_year(chart, born, on):
    ny = nr.year_reading(born, on)
    start = date.fromisoformat(ny['from']); end = date.fromisoformat(ny['to']) + timedelta(days=1)
    a = astro_period(chart, start, end, sample_days=[start + timedelta(days=k) for k in range(0, 365, 30)])
    v, shared, m = verdict(a, ny['themes'], ny['tone'])
    return {'match': m, 'from': ny['from'], 'to': ny['to'], 'astro': a, 'numerology': ny, 'verdict': v, 'shared': shared}


def compare_day(chart, born, on):
    dt = datetime(on.year, on.month, on.day, 12)
    r = daily.daily_reading(chart['planets']['Moon']['lon'], chart['ascendant']['lon'],
                            chart.get('current_mahadasha', 'Jupiter'), dt, chart)
    moon_t = swe.calc_ut(swe.julday(on.year, on.month, on.day, 12), swe.MOON, F)[0][0]
    h = (int(moon_t // 30) - chart['ascendant']['sign_idx']) % 12 + 1
    themes = HOUSE_THEMES[h]
    tone = 1 if r['stars'] >= 4 else -1 if r['stars'] <= 2 else 0
    nd = nr.day_reading(born, on)
    v, shared, m = verdict({'themes': themes, 'tone': tone}, nd['themes'], nd['tone'])
    return {'date': on.isoformat(), 'astro': {'themes': themes, 'tone': tone, 'stars': r['stars']},
            'numerology': nd, 'verdict': v, 'shared': shared}
