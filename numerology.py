"""Numerology calculator implementing the rules fixed in the Numerology Knowledge Base (N1.7, N9.2).

House rules:
  Life Path      method (a): add every digit of DDMMYYYY, keep 11/22/33 if reached before the final reduction
  Name numbers   whole-name addition (all letters, then reduce); Y is a consonant when followed by a vowel
  Name used      AAYUSH POUDEL for Pythagorean and Chaldean (BASUDEV kept for reference)
  Personal year  starts on the birthday; PY = reduce(birth day + birth month + year of the latest birthday)
  Personal month PY + calendar month; personal day = personal month + calendar day
  Pinnacles      P1 = M+D, P2 = D+Y, P3 = P1+P2, P4 = M+Y; first ends at 36 minus the reduced Life Path
  Challenges     C1 = |M-D|, C2 = |D-Y|, C3 = |C1-C2|, C4 = |M-Y|
  Period cycles  month, day, year; Decoz convention: first change at the first PY 1 on or after age 28
  Karmic debt    13, 14, 16, 19 met anywhere on the way down; for personal years, in the digit sum of the birthday year
"""
from datetime import date

MASTERS = (11, 22, 33)
KARMIC = (13, 14, 16, 19)
PYTH = {c: (i % 9) + 1 for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ')}
CHALD = {**{c: 1 for c in 'AIJQY'}, **{c: 2 for c in 'BKR'}, **{c: 3 for c in 'CGLS'},
         **{c: 4 for c in 'DMT'}, **{c: 5 for c in 'EHNX'}, **{c: 6 for c in 'UVW'},
         **{c: 7 for c in 'OZ'}, **{c: 8 for c in 'FP'}}
ANK_PLANET = {1: 'Sun', 2: 'Moon', 3: 'Jupiter', 4: 'Rahu', 5: 'Mercury', 6: 'Venus',
              7: 'Ketu', 8: 'Saturn', 9: 'Mars'}


def digits(n):
    return sum(int(d) for d in str(n))


def reduce(n, keep=MASTERS):
    """Reduce to one digit, stopping at a master number if keep is given."""
    while n > 9 and n not in keep:
        n = digits(n)
    return n


def chain(n):
    """Every value from the total down to the final number, e.g. 49 -> [49, 13, 4]."""
    out = [n]
    while n > 9 and n not in MASTERS:
        n = digits(n)
        out.append(n)
    return out


def karmic(n):
    """Karmic debt numbers met on the way down (13, 14, 16, 19)."""
    return [v for v in chain(n) if v in KARMIC]


def is_vowel(word, i):
    c = word[i]
    if c in 'AEIOU':
        return True
    if c == 'Y':
        nxt = word[i + 1] if i + 1 < len(word) else ''
        return nxt not in 'AEIOU'
    return False


def life_path(born):
    total = digits(born.strftime('%d%m%Y'))
    return total, reduce(total)


def name_numbers(name, table=PYTH):
    words = name.upper().split()
    allv = sum(table[c] for w in words for c in w)
    vow = sum(table[w[i]] for w in words for i in range(len(w)) if is_vowel(w, i))
    con = allv - vow
    return {'expression': (allv, karmic(allv), reduce(allv)),
            'soul_urge': (vow, karmic(vow), reduce(vow)),
            'personality': (con, karmic(con), reduce(con))}


def personal_year(born, on):
    y = on.year if (on.month, on.day) >= (born.month, born.day) else on.year - 1
    total = born.day + born.month + y
    return y, karmic(digits(y)), reduce(total, ())


def personal_month(born, on):
    return reduce(personal_year(born, on)[2] + on.month, ())


def personal_day(born, on):
    return reduce(personal_month(born, on) + on.day, ())


def pinnacles(born):
    m, d, y = reduce(born.month, ()), reduce(born.day, ()), reduce(digits(born.year), ())
    p1, p2 = reduce(m + d), reduce(d + y)
    p3, p4 = reduce(p1 + p2), reduce(m + y)
    c1, c2 = abs(m - d), abs(d - y)
    c3, c4 = abs(c1 - c2), abs(m - y)
    lp_root = reduce(life_path(born)[1], ())
    end1 = 36 - lp_root
    ages = [(0, end1), (end1, end1 + 9), (end1 + 9, end1 + 18), (end1 + 18, None)]
    return list(zip(ages, (p1, p2, p3, p4), (c1, c2, c3, c4)))


def period_cycles(born):
    """Three period cycles (month, day, year), Decoz convention (N12.3): the first ends at the
    first personal year 1 on or after the 28th birthday; the second lasts 27 years."""
    m, d, y = reduce(born.month), reduce(born.day), reduce(digits(born.year))
    year = born.year + 28
    while personal_year(born, date(year, born.month, born.day))[2] != 1:
        year += 1
    first_end = date(year, born.month, born.day)
    second_end = date(year + 27, born.month, born.day)
    return [(born, first_end, m), (first_end, second_end, d), (second_end, None, y)]


def _selftest():
    # Source examples (N4, N9)
    assert life_path(date(1985, 11, 17)) == (33, 33)           # method (a); the source's method (b) gives 6
    assert life_path(date(1990, 3, 3))[1] == 7
    jos = name_numbers('JAMES OLIVER SMITH')
    assert (jos['expression'][2], jos['soul_urge'][2], jos['personality'][2]) == (9, 8, 1)
    erw = name_numbers('EMMA ROSE WILLIAMS')
    assert (erw['expression'][2], erw['soul_urge'][2], erw['personality'][2]) == (7, 9, 7)
    assert reduce(17 + 11 + 2026, ()) == 2                       # personal year example (calendar start)
    # Aayush
    b = date(1995, 12, 6)
    assert life_path(b) == (33, 33)
    ap = name_numbers('AAYUSH POUDEL')
    assert ap['expression'] == (49, [13], 4) and ap['soul_urge'] == (19, [19], 1) and ap['personality'] == (30, [], 3)
    assert personal_year(b, date(2030, 1, 1))[1] == [13]           # karmic year Dec 2029 to Dec 2030
    assert sum(CHALD[c] for c in 'AAYUSHPOUDEL') == 50
    assert personal_year(b, date(2026, 11, 11))[2] == 9
    assert personal_year(b, date(2026, 12, 6))[2] == 1
    assert personal_month(b, date(2027, 7, 15)) == 8
    assert [p for _, p, _ in pinnacles(b)] == [9, 3, 3, 9]
    assert [c for _, _, c in pinnacles(b)] == [3, 0, 3, 3]
    assert [c for _, _, c in period_cycles(b)] == [3, 6, 6]
    assert period_cycles(b)[1][0] == date(2026, 12, 6)
    return 'all checks passed'


if __name__ == '__main__':
    print(_selftest())
    b = date(1995, 12, 6)
    print('Life Path', life_path(b))
    print('AAYUSH POUDEL', name_numbers('AAYUSH POUDEL'))
    print('BASUDEV', name_numbers('BASUDEV'))
    print('Pinnacles', pinnacles(b))
