"""Money trend for the website: the engine's monthly money index for the six months
before the current month, the current month and the six months after it.

Index: 3 + average daily money score x MONEY_SPREAD (3 = neutral), the same index used
in the forecast work. Bands, from the income history check of 13 Nov 2026 (one person,
so indicative only): below 3.0 tight, 3.0 to 3.7 mixed, 3.7 and above easier.
"""
import calendar
from datetime import date, datetime

import daily


def _shift(y, m, k):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1


def band(v):
    return 'easier' if v >= 3.7 else 'mixed' if v >= 3.0 else 'tight'


def money_curve(chart, today=None, before=6, after=6):
    today = today or date.today()
    moon = chart['planets']['Moon']['lon']; asc = chart['ascendant']['lon']
    md = chart.get('current_mahadasha', 'Jupiter')
    av = daily._chart_av(chart)
    out = []
    for k in range(-before, after + 1):
        y, m = _shift(today.year, today.month, k)
        n = calendar.monthrange(y, m)[1]
        tot = 0
        for d in range(1, n + 1):
            dt = datetime(y, m, d)
            m_, a_, p_ = daily._levels(chart, dt, md)
            tot += daily.compute_day(moon, m_, dt, a_, asc, p_, av)['money']
        v = round(3 + tot / n * daily.MONEY_SPREAD, 2)
        out.append({'month': f"{y}-{m:02d}", 'label': f"{calendar.month_abbr[m]} {str(y)[2:]}",
                    'value': v, 'band': band(v), 'when': 'past' if k < 0 else 'now' if k == 0 else 'future'})
    return out


if __name__ == '__main__':
    import engine, time
    c = engine.compute_chart(1995, 12, 6, 22, 0, 26.6483, 85.80, 5.75)
    t = time.time(); r = money_curve(c, date(2026, 12, 13)); print(round(time.time() - t, 2), 's')
    for x in r: print(x)
