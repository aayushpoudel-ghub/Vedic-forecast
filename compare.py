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
    tot_o = tot_m = tot_w = tot_l = tot_md = 0
    scored = days if len(days) <= 62 else days[::5]   # a year is sampled every fifth day
    per_day = []
    for d in scored:
        dt = datetime(d.year, d.month, d.day)
        m_, a_, p_ = daily._levels(chart, dt, md)
        r = daily.compute_day(moon, m_, dt, a_, asc_lon, p_, av)
        tot_o += r['overall']; tot_m += r['money']; tot_w += r['work']
        tot_l += r['love']; tot_md += r['mood']
        per_day.append((r['overall'], d))
    overall = tot_o / len(scored); money = 3 + tot_m / len(scored) * daily.MONEY_SPREAD
    work = tot_w / len(scored)
    k = len(scored)
    to5 = lambda x, sp: max(1, min(5, round(3 + x * sp)))
    area_stars = {'work': to5(tot_w / k, 0.7), 'money': max(1, min(5, round(money))),
                  'love': to5(tot_l / k, 0.9), 'mood': to5(tot_md / k, 0.7), 'overall': to5(tot_o / k, 0.55)}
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
            'best_days': best, 'hard_days': hard, 'area_stars': area_stars}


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


# Detailed, plain-language comparison (13 Dec 2026)
HOUSE_PLAIN = {1: 'you and your energy', 2: 'money and family', 3: 'effort and communication',
               4: 'home and inner peace', 5: 'learning and creativity', 6: 'daily work and competition',
               7: 'partnerships and contracts', 8: 'sudden change and hidden matters', 9: 'luck, travel and study',
               10: 'career and status', 11: 'gains and networks', 12: 'endings, expenses and faraway places'}
TARA_PLAIN = {'Janma': 'a sensitive day linked to your birth star, best kept simple',
              'Sampat': 'a day that favours gains', 'Vipat': 'an obstacle day, with small blocks likely',
              'Kshema': 'a day of support and well-being', 'Pratyak': 'a day when things push back',
              'Sadhana': 'an achievement day, when effort pays', 'Naidhana': 'the toughest day of your nine-day star cycle',
              'Mitra': 'a friendly day', 'Param Mitra': 'a very friendly day'}
AREA_LABEL = {'work': 'Work', 'money': 'Money', 'love': 'Love & people', 'mood': 'Energy & mood'}
NUM_AREAS = {1: ['work'], 2: ['love'], 3: ['love', 'mood'], 4: ['work'], 5: ['mood'], 6: ['love'],
             7: ['mood'], 8: ['money', 'work'], 9: ['mood'], 11: ['mood', 'love'], 22: ['work'], 33: ['love']}
NUM_AREA_REASON = {1: 'new starts', 2: 'cooperation', 3: 'expression and people', 4: 'steady work',
                   5: 'change', 6: 'home and the people close to you', 7: 'rest and reflection',
                   8: 'money and career moves', 9: 'finishing and letting go', 11: 'intuition',
                   22: 'building', 33: 'caring for others'}


def _ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _lord_plain(chart, lord):
    asc = chart['ascendant']['sign_idx']
    ruled = [h for h in range(1, 13) if RULERS[(asc + h - 1) % 12] == lord] if lord not in ('Rahu', 'Ketu') else []
    sits = chart['planets'][lord]['house']
    if ruled:
        return f"{lord}, which in your chart looks after {' and '.join(HOUSE_PLAIN[h] for h in ruled)}"
    return f"{lord}, which in your chart sits in your area of {HOUSE_PLAIN[sits]}"


def _areas(astro_stars, number):
    focus = NUM_AREAS.get(number, [])
    rows = []
    for a in ('work', 'money', 'love', 'mood'):
        s = astro_stars[a]; f = a in focus
        if f and s >= 4:
            v = 'Both highlight it'
        elif f and s <= 2:
            v = 'Numerology highlights it; astrology says go carefully'
        elif f:
            v = 'Numerology highlights it; astrology says average'
        elif s >= 4:
            v = 'Astrology highlights it'
        elif s <= 2:
            v = 'Astrology says go carefully'
        else:
            v = 'Average for both'
        rows.append({'area': AREA_LABEL[a], 'astro_stars': s, 'numerology_focus': f, 'together': v})
    return rows


def _blend(astro_stars, number, action, period, better):
    focus = NUM_AREAS.get(number, ['mood'])[0]
    s = astro_stars[focus]
    area = AREA_LABEL[focus].lower()
    if s >= 4:
        out = f"Both line up on {area}. {action} Astrology rates {area} {s} out of 5, so this is a good {period} to act on it."
    elif s == 3:
        out = f"{action} Astrology rates {area} {s} out of 5: steady progress is realistic, no need to force it."
    else:
        out = (f"{action} But astrology rates {area} only {s} out of 5 this {period}, so prepare now and save the decisive step"
               + (f" for {better}." if better else " for a stronger moment."))
    for other in NUM_AREAS.get(number, [])[1:]:
        if astro_stars[other] <= 2:
            out += f" Keep {AREA_LABEL[other].lower()} steps low-key, though: astrology rates it only {astro_stars[other]} out of 5."
    o = astro_stars['overall']
    if o <= 2:
        out += f" Overall, astrology sees a demanding {period}: keep plans flexible."
    elif o >= 4:
        out += f" Overall, astrology sees a strong {period}."
    return out


def explain_day(chart, born, on):
    md = chart.get('current_mahadasha', 'Jupiter')
    dt = datetime(on.year, on.month, on.day, 12)
    r = daily.daily_reading(chart['planets']['Moon']['lon'], chart['ascendant']['lon'], md, dt, chart)
    base = compare_day(chart, born, on)
    moon_t = swe.calc_ut(swe.julday(on.year, on.month, on.day, 12), swe.MOON, F)[0][0]
    h = (int(moon_t // 30) - chart['ascendant']['sign_idx']) % 12 + 1
    stars = {'work': r['work_stars'], 'money': r['money_stars'], 'love': r['love_stars'],
             'mood': r['mood_stars'], 'overall': r['stars']}
    nd = nr.day_reading(born, on); pm = nr.month_reading(born, on)['number']
    better = None
    focus = NUM_AREAS.get(nd['number'], ['mood'])[0]
    for k in range(1, 8):
        d2 = on + timedelta(days=k)
        r2 = daily.daily_reading(chart['planets']['Moon']['lon'], chart['ascendant']['lon'], md,
                                 datetime(d2.year, d2.month, d2.day, 12), chart)
        if r2[focus + '_stars'] >= 4 or (r2[focus + '_stars'] >= 3 and r2['stars'] >= 4):
            better = d2.strftime('%A %d %B').replace(' 0', ' '); break
    return dict(base,
        astro_says=[f"The Moon is moving through your area of {HOUSE_PLAIN[h]}.",
                    f"Your star pattern today: {TARA_PLAIN.get(r['tara'], 'an ordinary day')}.",
                    f"Overall {stars['overall']} out of 5 (work {stars['work']}, money {stars['money']}, love {stars['love']}, mood {stars['mood']})."],
        num_says=[f"Personal day {nd['number']}: your personal month {pm} plus the date {on.day} reduces to {nd['number']}.",
                  f"Day {nd['number']} is about {NUM_AREA_REASON.get(nd['number'], 'balance')}. {nd['text']}"],
        areas=_areas(stars, nd['number']),
        how=_blend(stars, nd['number'], nd['text'], 'day', better))


def explain_month(chart, born, year, month):
    base = compare_month(chart, born, year, month)
    a = base['astro']; nm = base['numerology']
    start = date(year, month, 1); end = date(year + (month == 12), month % 12 + 1, 1)
    lords = []
    for d in (start, start + timedelta(days=10), start + timedelta(days=20)):
        _, _, pd = daily._levels(chart, datetime(d.year, d.month, d.day, 12), chart.get('current_mahadasha', 'Jupiter'))
        if pd and pd not in lords:
            lords.append(pd)
    asc = chart['ascendant']['sign_idx']
    says = [f"This month's timing is run by {_lord_plain(chart, lords[0])}." if lords else '']
    if len(lords) > 1:
        says.append(f"Later in the month it passes to {_lord_plain(chart, lords[1])}.")
    for name, sgn, when in _ingresses(start, end):
        hh = (sgn - asc) % 12 + 1
        says.append(f"{name} moves into your area of {HOUSE_PLAIN[hh]} on {when.day} {calendar.month_name[when.month]}.")
    st = a['area_stars']
    says.insert(0, f"Overall {st['overall']} out of 5 for the month (work {st['work']}, money {st['money']}, love {st['love']}, mood {st['mood']}).")
    py = nm.get('year_number'); m = month
    better = ', '.join(_ordinal(x) for x in a['best_days']) if a['best_days'] else None
    return dict(base,
        astro_says=[x for x in says if x],
        num_says=[f"Personal month {nm['number']}: your personal year {py} plus month {m} reduces to {nm['number']}.",
                  f"Month {nm['number']} is about {NUM_AREA_REASON.get(nm['number'], 'balance')}. {nm['text']}"],
        areas=_areas(st, nm['number']),
        how=_blend(st, nm['number'], nm['text'], 'month', f"the {better}" if better else None))


def explain_year(chart, born, on):
    base = compare_year(chart, born, on)
    a = base['astro']; ny = base['numerology']
    start = date.fromisoformat(base['from']); end = date.fromisoformat(base['to']) + timedelta(days=1)
    md = chart.get('current_mahadasha', 'Jupiter')
    _, ad, _ = daily._levels(chart, datetime(start.year, start.month, start.day, 12), md)
    asc = chart['ascendant']['sign_idx']
    says = []
    if ad:
        says.append(f"Your main timer for this stretch is {_lord_plain(chart, ad)}.")
    for name, sgn, when in _ingresses(start, end):
        if name in ('Jupiter', 'Saturn', 'Rahu'):
            hh = (sgn - asc) % 12 + 1
            says.append(f"{name} moves into your area of {HOUSE_PLAIN[hh]} on {when.day} {calendar.month_name[when.month]} {when.year}.")
    st = a['area_stars']
    says.insert(0, f"Overall {st['overall']} out of 5 for the year (work {st['work']}, money {st['money']}, love {st['love']}, mood {st['mood']}).")
    y = ny['number']
    return dict(base,
        astro_says=says[:7],
        num_says=[f"Personal year {y}, from your birthday on {start.day} {calendar.month_name[start.month]} {start.year}.",
                  ny['detail']['focus']],
        areas=_areas(st, y),
        how=_blend(st, y, ny['text'], 'year', None))
