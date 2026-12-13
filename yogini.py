"""Yogini dasha: 8 yoginis, 36-year cycle, started from the Moon's nakshatra.

Rules (Parashara / Mansagari as used by JHora and PyJHora):
  start yogini   = (nakshatra number + 3) mod 8, with 0 read as 8
  balance        = unexpired fraction of the Moon's nakshatra x years of the start yogini
  antardasha     = MD years x AD years / 36, starting from the MD's own yogini
  pratyantar     = AD years x PD years / 36, starting from the AD's own yogini
  year length    = sidereal year (365.256363 days), the PyJHora default
Verified against PyJHora jhora.horoscope.dhasa.graha.yogini (see _selftest).
"""
from datetime import datetime, timedelta

YOGINIS = [  # order of the cycle
    ('Mangala', 'Moon', 1), ('Pingala', 'Sun', 2), ('Dhanya', 'Jupiter', 3),
    ('Bhramari', 'Mars', 4), ('Bhadrika', 'Mercury', 5), ('Ulka', 'Saturn', 6),
    ('Siddha', 'Venus', 7), ('Sankata', 'Rahu', 8),
]
NATURE = {'Mangala': 'benefic', 'Pingala': 'malefic', 'Dhanya': 'benefic', 'Bhramari': 'malefic',
          'Bhadrika': 'benefic', 'Ulka': 'malefic', 'Siddha': 'benefic', 'Sankata': 'malefic'}
YEAR = 365.256363
NAK = 360 / 27


def periods(moon_lon, born, levels=2, cycles=2):
    """List of dicts: name, lord, years, start, end, level, parent. born is local datetime."""
    nak = int(moon_lon // NAK)                      # 0 based
    frac_left = 1 - (moon_lon % NAK) / NAK
    k = (nak + 1 + 3) % 8
    k = 8 if k == 0 else k
    idx = k - 1
    first_years = YOGINIS[idx][2]
    start = born - timedelta(days=(1 - frac_left) * first_years * YEAR)
    out = []

    def split(parent_idx, p_start, p_years, level, parent_name):
        sub = p_start
        for j in range(8):
            i = (parent_idx + j) % 8
            name, lord, yrs = YOGINIS[i]
            d = p_years * yrs / 36
            end = sub + timedelta(days=d * YEAR)
            row = {'name': name, 'lord': lord, 'years': d, 'start': sub, 'end': end,
                   'level': level, 'parent': parent_name}
            out.append(row)
            if level < levels:
                split(i, sub, d, level + 1, parent_name + '/' + name if parent_name else name)
            sub = end

    s = start
    for c in range(cycles * 8):
        i = (idx + c) % 8
        name, lord, yrs = YOGINIS[i]
        e = s + timedelta(days=yrs * YEAR)
        out.append({'name': name, 'lord': lord, 'years': yrs, 'start': s, 'end': e, 'level': 1, 'parent': ''})
        if levels > 1:
            split(i, s, yrs, 2, name)
        s = e
    return out


def running(moon_lon, born, when, levels=3):
    """(MD, AD, PD) yogini names running on a date."""
    res = []
    rows = periods(moon_lon, born, levels=levels, cycles=3)
    for lv in range(1, levels + 1):
        prefix = '/'.join(res)
        for r in rows:
            if r['level'] == lv and r['parent'] == prefix and r['start'] <= when < r['end']:
                res.append(r['name'])
                break
    return tuple(res)


def lord_of(name):
    return {n: l for n, l, _ in YOGINIS}[name]


def _selftest():
    import engine
    c = engine.compute_chart(1995, 12, 6, 22, 0, 26.6483, 85.80, 5.75)
    born = datetime(1995, 12, 6, 22, 0)
    rows = periods(c['planets']['Moon']['lon'], born, levels=2)
    md = [r for r in rows if r['level'] == 1]
    # PyJHora: Siddha from 1992-10-01, Ulka 2022-10-02 to 2028-10-01
    def near(d, y, m, dd, tol=5):  # PyJHora maps years to the Sun's motion, so sub-periods differ by up to 4 days
        return abs((d - datetime(y, m, dd)).days) <= tol
    assert md[0]['name'] == 'Siddha' and near(md[0]['start'], 1992, 10, 1)
    ulka = [r for r in md if r['name'] == 'Ulka'][0]
    assert near(ulka['start'], 2022, 10, 2) and near(ulka['end'], 2028, 10, 1)
    ad = {r['name']: r for r in rows if r['level'] == 2 and r['parent'] == 'Ulka' and r['start'] < datetime(2028, 10, 1)}
    assert near(ad['Dhanya']['start'], 2026, 10, 2) and near(ad['Bhramari']['start'], 2027, 3, 29)
    assert near(ad['Bhadrika']['start'], 2027, 12, 1)
    return 'yogini checks passed'


if __name__ == '__main__':
    print(_selftest())
