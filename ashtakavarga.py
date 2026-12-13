"""Ashtakavarga: Bhinnashtakavarga (BAV) for the 7 planets and Sarvashtakavarga (SAV).

Tables follow BPHS as translated by R. Santhanam and used by B.V. Raman (VARIANT='bphs').
VARIANT='pvr' applies P.V.R. Narasimha Rao's reading (the Jagannatha Hora / PyJHora default),
which changes 4 entries in the Moon's table and 1 in Venus's. Planet totals are identical
in both: Sun 48, Moon 49, Mars 39, Mercury 54, Jupiter 56, Venus 52, Saturn 39 (SAV 337).

Houses are counted from each contributor's sign (contributor = 1).
"""
import copy

PLANETS = ['Sun', 'Moon', 'Mars', 'Mercury', 'Jupiter', 'Venus', 'Saturn']
SOURCES = PLANETS + ['Lagna']
SIGNS = ['Aries', 'Taurus', 'Gemini', 'Cancer', 'Leo', 'Virgo', 'Libra', 'Scorpio',
         'Sagittarius', 'Capricorn', 'Aquarius', 'Pisces']

# TABLE[target][source] = benefic houses counted from source
TABLE_BPHS = {
    'Sun': {'Sun': [1,2,4,7,8,9,10,11], 'Moon': [3,6,10,11], 'Mars': [1,2,4,7,8,9,10,11],
            'Mercury': [3,5,6,9,10,11,12], 'Jupiter': [5,6,9,11], 'Venus': [6,7,12],
            'Saturn': [1,2,4,7,8,9,10,11], 'Lagna': [3,4,6,10,11,12]},
    'Moon': {'Sun': [3,6,7,8,10,11], 'Moon': [1,3,6,7,10,11], 'Mars': [2,3,5,6,9,10,11],
             'Mercury': [1,3,4,5,7,8,10,11], 'Jupiter': [1,4,7,8,10,11,12], 'Venus': [3,4,5,7,9,10,11],
             'Saturn': [3,5,6,11], 'Lagna': [3,6,10,11]},
    'Mars': {'Sun': [3,5,6,10,11], 'Moon': [3,6,11], 'Mars': [1,2,4,7,8,10,11],
             'Mercury': [3,5,6,11], 'Jupiter': [6,10,11,12], 'Venus': [6,8,11,12],
             'Saturn': [1,4,7,8,9,10,11], 'Lagna': [1,3,6,10,11]},
    'Mercury': {'Sun': [5,6,9,11,12], 'Moon': [2,4,6,8,10,11], 'Mars': [1,2,4,7,8,9,10,11],
                'Mercury': [1,3,5,6,9,10,11,12], 'Jupiter': [6,8,11,12], 'Venus': [1,2,3,4,5,8,9,11],
                'Saturn': [1,2,4,7,8,9,10,11], 'Lagna': [1,2,4,6,8,10,11]},
    'Jupiter': {'Sun': [1,2,3,4,7,8,9,10,11], 'Moon': [2,5,7,9,11], 'Mars': [1,2,4,7,8,10,11],
                'Mercury': [1,2,4,5,6,9,10,11], 'Jupiter': [1,2,3,4,7,8,10,11], 'Venus': [2,5,6,9,10,11],
                'Saturn': [3,5,6,12], 'Lagna': [1,2,4,5,6,7,9,10,11]},
    'Venus': {'Sun': [8,11,12], 'Moon': [1,2,3,4,5,8,9,11,12], 'Mars': [3,5,6,9,11,12],
              'Mercury': [3,5,6,9,11], 'Jupiter': [5,8,9,10,11], 'Venus': [1,2,3,4,5,8,9,10,11],
              'Saturn': [3,4,5,8,9,10,11], 'Lagna': [1,2,3,4,5,8,9,11]},
    'Saturn': {'Sun': [1,2,4,7,8,10,11], 'Moon': [3,6,11], 'Mars': [3,5,6,10,11,12],
               'Mercury': [6,8,9,10,11,12], 'Jupiter': [5,6,11,12], 'Venus': [6,11,12],
               'Saturn': [3,5,6,11], 'Lagna': [1,3,4,6,10,11]},
}
TOTALS = {'Sun': 48, 'Moon': 49, 'Mars': 39, 'Mercury': 54, 'Jupiter': 56, 'Venus': 52, 'Saturn': 39}


def _table(variant):
    t = copy.deepcopy(TABLE_BPHS)
    if variant == 'pvr':
        t['Moon']['Moon'] = [1,3,6,7,9,10,11]
        t['Moon']['Mars'] = [2,3,5,6,10,11]
        t['Moon']['Jupiter'] = [1,2,4,7,8,10,11]
        t['Venus']['Mars'] = [3,4,6,9,11,12]
    for p in PLANETS:
        assert sum(len(v) for v in t[p].values()) == TOTALS[p], p
    return t


def compute(chart, variant='bphs'):
    """Return dict with 'bav' {planet: [12 bindus by sign, Aries..Pisces]},
    'sav' [12], 'sav_by_house' [12, house 1..12], and per-planet contributor detail."""
    t = _table(variant)
    pos = {p: chart['planets'][p]['sign_idx'] for p in PLANETS}
    pos['Lagna'] = chart['ascendant']['sign_idx']
    bav, detail = {}, {}
    for target in PLANETS:
        row = [0] * 12
        det = [[] for _ in range(12)]
        for src in SOURCES:
            for h in t[target][src]:
                s = (pos[src] + h - 1) % 12
                row[s] += 1
                det[s].append(src)
        bav[target] = row
        detail[target] = det
    sav = [sum(bav[p][s] for p in PLANETS) for s in range(12)]
    asc = pos['Lagna']
    sav_house = [sav[(asc + h) % 12] for h in range(12)]
    return {'bav': bav, 'sav': sav, 'sav_by_house': sav_house, 'detail': detail, 'variant': variant}


def kakshya(lon):
    """Kakshya (1/8 of a sign, 3 deg 45 min) and its lord, in the classical order."""
    order = ['Saturn', 'Jupiter', 'Mars', 'Sun', 'Venus', 'Mercury', 'Moon', 'Lagna']
    k = int((lon % 30) // 3.75)
    return k + 1, order[k]
