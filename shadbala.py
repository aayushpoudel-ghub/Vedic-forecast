"""Full Shadbala (six-fold strength) via PyJHora, used to replace the simplified strength score.

Shadbala in PyJHora (strength.shad_bala) includes sthana, kaala, dig, cheshta, naisargika and drik bala,
and the ratio to the classical minimum (BPHS: Sun 6.5, Moon 6, Mars 5, Mercury 7, Jupiter 6.5,
Venus 5.5, Saturn 5 rupas). Nodes are set to mean nodes to match engine.py.
Ratio to 0-10 score: score = 5.5 + (ratio - 1.1) x 10, clamped to 0..10, so
ratio 1.0 (exactly the minimum) = 4.5 moderate, 1.1 = 5.5 strong, 1.25 = 7.0 very strong,
0.9 = 3.5 weak, 0.75 = 2.0 very weak.
"""
import contextlib, io
from functools import lru_cache

PLANETS = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn']
# BPHS minimum requirement in rupas. PyJHora's own ratio divides the Sun by 5, so the ratio is recomputed here.
MINIMUM = {'Sun': 6.5, 'Moon': 6.0, 'Mars': 5.0, 'Mercury': 7.0, 'Jupiter': 6.5, 'Venus': 5.5, 'Saturn': 5.0}
COMPONENTS = ['sthana', 'kaala', 'dig', 'cheshta', 'naisargika', 'drik', 'total_virupa', 'rupas', 'ratio']


@lru_cache(maxsize=64)
def _compute(y, m, d, hh, mm, lat, lon, tz):
    with contextlib.redirect_stdout(io.StringIO()):
        from jhora import utils
        from jhora.panchanga import drik
        drik.set_ayanamsa_mode('LAHIRI')
        drik.set_planet_list(set_rahu_ketu_as_true_nodes=False)
        from jhora.horoscope.chart import strength
        place = drik.Place('birth', lat, lon, tz)
        jd = utils.julian_day_number(drik.Date(y, m, d), (hh, mm, 0))
        sb = strength.shad_bala(jd, place)
    out = {p: {c: round(float(sb[i][k]), 2) for i, c in enumerate(COMPONENTS)} for k, p in enumerate(PLANETS)}
    for p, v in out.items():
        v['ratio_pyjhora'] = v['ratio']
        v['ratio'] = round(v['total_virupa'] / 60 / MINIMUM[p], 2)
    return out


def shadbala(chart):
    """Shadbala per planet for a chart from engine.compute_chart, or None if unavailable."""
    b = chart.get('birth_local'); pl = chart.get('birth_place')
    if b is None or pl is None:
        return None
    try:
        return _compute(b.year, b.month, b.day, b.hour, b.minute, *pl)
    except Exception:
        return None


def score(ratio):
    return max(0.0, min(10.0, 5.5 + (ratio - 1.1) * 10))


if __name__ == '__main__':
    import engine, time
    t = time.time()
    c = engine.compute_chart(1995, 12, 6, 22, 0, 26.6483, 85.80, 5.75)
    for p, v in shadbala(c).items():
        print(f"{p:8s} rupas {v['rupas']:5.2f} ratio {v['ratio']:4.2f} score {score(v['ratio']):4.1f}")
    print('seconds', round(time.time() - t, 1))
