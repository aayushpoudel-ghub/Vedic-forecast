"""Numerology readings for the website: core numbers plus personal year, month and day.

Rules come from numerology.py (the house rules fixed in the Numerology Knowledge Base):
  Life Path       every digit of DDMMYYYY added, master numbers 11, 22, 33 kept
  Name numbers    Pythagorean, whole name; Y is a consonant before a vowel
  Personal year   starts on the birthday (not on 1 January)
  Indian numbers  Mulank (birth day), Bhagyank (whole date), Namank (Chaldean name total)

Plain language, same voice as daily.py. No jargon outside the 'detail' fields.
"""
import unicodedata
from datetime import date, timedelta
import numerology as n
import numerology_texts as tx


def clean_name(name):
    """Letters A to Z and single spaces only: accents removed (é to E), hyphens and apostrophes dropped."""
    if not name:
        return ''
    s = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().upper()
    s = ''.join(c if c.isalpha() else (' ' if c in ' -' else '') for c in s)
    return ' '.join(s.split())

THEMES = {  # the shared vocabulary used by compare.py
    1: ['start'], 2: ['waiting', 'partnership'], 3: ['communication'], 4: ['work'],
    5: ['change'], 6: ['home'], 7: ['learning', 'inward'], 8: ['money', 'work'], 9: ['ending'],
    11: ['inward', 'partnership'], 22: ['work'], 33: ['home', 'communication'],
}
TONE = {1: 1, 2: 0, 3: 1, 4: 0, 5: 0, 6: 0, 7: -1, 8: 1, 9: -1, 11: 0, 22: 1, 33: 0}

ESSENCE = {
    1: "the starter: independent, driven, happiest leading its own thing",
    2: "the connector: diplomatic, patient, great at reading a room",
    3: "the communicator: expressive, social, turns ideas into words",
    4: "the builder: practical, steady, makes things that last",
    5: "the explorer: restless, adaptable, learns by doing and moving",
    6: "the carer: responsible, warm, the one people lean on",
    7: "the thinker: analytical, private, digs until it makes sense",
    8: "the achiever: ambitious, organised, good with money and power",
    9: "the humanitarian: generous, big-picture, finishes what others start",
    11: "the intuitive (a master number): sensitive, inspiring, a bit of a lightning rod",
    22: "the master builder (a master number): turns big visions into real structures",
    33: "the master teacher (a master number): helps others grow, often by explaining and caring",
}

YEAR = {
    1: "A brand-new nine-year cycle starts. Plant seeds: new job, new project, new you. Don't wait for permission.",
    2: "A slower, people-focused year. Partnerships, patience and teamwork pay off more than pushing solo.",
    3: "A visible, social year. Speak up, share your work, say yes to things that put you in front of people.",
    4: "A work-hard, build-the-foundations year. Not glamorous, very worth it.",
    5: "A year of change and movement. Expect the unexpected and stay flexible.",
    6: "A home-and-responsibility year. Family, commitments and settling in take centre stage.",
    7: "A quieter, reflective year. Study, rethink, sharpen your skills before the next push.",
    8: "A power-and-money year. Career results and financial decisions come to the front.",
    9: "A closing-chapter year. Finish, clear out and make room. Big new commitments fit better after your next birthday.",
}
MONTH = {
    1: "Fresh-start energy: begin something, even small.",
    2: "Patience month. Things depend on other people's timing; cooperate and follow up.",
    3: "Talk, share, be seen. Good for interviews, posts and presentations.",
    4: "Heads-down work. Build, organise, do the boring important stuff.",
    5: "Change is in the air: a move, a switch or a surprise. Stay flexible.",
    6: "Home, family and responsibilities ask for your attention.",
    7: "Slow down and think. Learning and reflection beat launching.",
    8: "Money and career month. Ask, negotiate, make the practical move.",
    9: "Wrap things up. Finish, let go, clear space for what's next.",
}
DAY = {
    1: "Start something today.", 2: "Be patient and cooperative today.",
    3: "A good day to talk and be seen.", 4: "Get the practical work done.",
    5: "Expect a change of plan; roll with it.", 6: "Look after home and the people close to you.",
    7: "Think, read, recharge.", 8: "Make the money or career move.",
    9: "Finish things off and let go.",
}
KARMIC_TEXT = {
    13: "Karmic 13: success comes through steady, patient work, not shortcuts.",
    14: "Karmic 14: freedom is the theme, and moderation is the lesson.",
    16: "Karmic 16: life can knock down what's built on ego; rebuilding makes you stronger.",
    19: "Karmic 19: learn to accept help; independence works best with others beside you.",
}
ANK_TRAIT = {
    'Sun': "confidence and leadership", 'Moon': "sensitivity and imagination",
    'Jupiter': "wisdom and teaching", 'Rahu': "unconventional, out-of-the-box drive",
    'Mercury': "quick thinking and communication", 'Venus': "harmony, comfort and creativity",
    'Ketu': "depth, detachment and research", 'Saturn': "discipline and endurance",
    'Mars': "energy, courage and action",
}


def _root(x):
    return n.reduce(x, ())


def _karmic_text(kar):
    return ' '.join(KARMIC_TEXT[k] for k in kar)


def core(born, name, birth_name=None):
    """Core numbers. born: date. name: name used daily. birth_name: optional second name."""
    name, birth_name = clean_name(name), clean_name(birth_name)
    total, lp = n.life_path(born)
    out = {'life_path': {'number': lp, 'total': total, 'karmic': n.karmic(total),
                         'karmic_text': _karmic_text(n.karmic(total)),
                         'text': f"Life Path {lp}: {ESSENCE.get(lp, ESSENCE[_root(lp)])}.",
                         'about': tx.POSITION['life_path'], 'profile': tx.PROFILE.get(lp, tx.PROFILE[_root(lp)])}}
    if name and name.strip():
        nn = n.name_numbers(name)
        for key, label in [('expression', 'Expression (talents and work style)'),
                           ('soul_urge', 'Soul Urge (what you want deep down)'),
                           ('personality', 'Personality (how others see you)')]:
            tot, kar, num = nn[key]
            if tot == 0:  # e.g. a name with no vowels has no Soul Urge
                continue
            out[key] = {'number': num, 'total': tot, 'karmic': kar, 'karmic_text': _karmic_text(kar),
                        'text': f"{label} {num}: {ESSENCE.get(num, ESSENCE[_root(num)])}.",
                        'about': tx.POSITION[key], 'profile': tx.PROFILE.get(num, tx.PROFILE[_root(num)])}
        chald = sum(n.CHALD.get(c, 0) for c in name.upper() if c.isalpha())
        out['namank'] = {'number': _root(chald), 'total': chald, 'planet': n.ANK_PLANET[_root(chald)]}
    if birth_name and birth_name.strip():
        bn = n.name_numbers(birth_name)
        out['birth_name'] = {k: bn[k][2] for k in ('expression', 'soul_urge', 'personality')}
    bd = born.day
    # 11, 22 and 29 (2 + 9 = 11) keep their master number
    bnum = bd if bd in (11, 22) else 11 if n.digits(bd) == 11 else _root(bd)
    out['birthday'] = {'number': bnum,
                       'text': f"Birthday {bd}: a dash of {ESSENCE[bnum].split(':')[0].replace('the ', '').split(' (')[0]} energy."}
    mul = _root(born.day); bha = _root(total)
    out['mulank'] = {'number': mul, 'planet': n.ANK_PLANET[mul],
                     'text': f"Mulank {mul} ({n.ANK_PLANET[mul]}): {ANK_TRAIT[n.ANK_PLANET[mul]]}."}
    out['bhagyank'] = {'number': bha, 'planet': n.ANK_PLANET[bha],
                       'text': f"Bhagyank {bha} ({n.ANK_PLANET[bha]}): destiny leans on {ANK_TRAIT[n.ANK_PLANET[bha]]}."}
    return out


# groups used for the combination notes
INDEPENDENT = {1, 5, 8}
RELATIONAL = {2, 6, 9, 11, 33}
STRUCTURE = {4, 8, 22}
FREEDOM = {3, 5}
INWARD = {7, 11}
OUTWARD = {1, 3, 5}
TENSIONS = [
    (INDEPENDENT, RELATIONAL, "doing your own thing", "being there for others",
     "You'll do best when you lead something of your own that also helps people, instead of choosing one side."),
    (STRUCTURE, FREEDOM, "structure and security", "freedom and variety",
     "Build a stable base that leaves room for change: a steady role with new projects inside it suits you."),
    (INWARD, OUTWARD, "quiet depth", "being out in the world",
     "Plan for both: time alone to think, and time out with people to put those ideas to use."),
]
PAIRS = [('life_path', 'soul_urge'), ('life_path', 'expression'), ('soul_urge', 'personality')]
LABEL = {'life_path': 'Life Path', 'expression': 'Expression', 'soul_urge': 'Soul Urge',
         'personality': 'Personality', 'birthday': 'Birthday'}


def combinations(c):
    """Plain-language notes on how the core numbers work together (one note per kind of tension)."""
    notes = []
    found = {}
    for a, b in PAIRS:
        if a not in c or b not in c:
            continue
        x, y = c[a]['number'], c[b]['number']
        if _root(x) == _root(y):
            notes.append(f"Your {LABEL[a]} ({x}) and {LABEL[b]} ({y}) share the same energy, so what you want and how you live point the same way. Less inner tug-of-war.")
            continue
        for i, (g1, g2, *_rest) in enumerate(TENSIONS):
            if (x in g1 and y in g2) or (x in g2 and y in g1):
                found.setdefault(i, []).append((a, x, b, y))
                break
    for i, pairs in found.items():
        g1, g2, w1, w2, advice = TENSIONS[i]
        side1 = sorted({f"{LABEL[k]} {v}" for a, x, b, y in pairs for k, v in ((a, x), (b, y)) if v in g1})
        side2 = sorted({f"{LABEL[k]} {v}" for a, x, b, y in pairs for k, v in ((a, x), (b, y)) if v in g2})
        notes.append(f"A pull between {w1} ({', '.join(side1)}) and {w2} ({', '.join(side2)}). {advice}")
    roots = [_root(c[k]['number']) for k in LABEL if k in c]
    for r in sorted(set(roots)):
        if roots.count(r) >= 3:
            st = tx.PROFILE[r]['strengths']
            notes.append(f"The number {r} shows up {roots.count(r)} times in your core numbers, so its qualities are turned up loud. {st}")
    masters = sorted({c[k]['number'] for k in LABEL if k in c and c[k]['number'] in (11, 22, 33)})
    if masters:
        notes.append(f"You carry master number{'s' if len(masters) > 1 else ''} {', '.join(map(str, masters))}: more potential and more pressure. Many people only feel at home with it from their thirties on.")
    return notes


def _bday(y, born):
    """The birthday in year y. For 29 February in a non-leap year this is 1 March, matching
    numerology.personal_year, which only moves to the new year once 29 February has passed."""
    try:
        return date(y, born.month, born.day)
    except ValueError:
        return date(y, 3, 1)


MONTH_NAMES = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
               'September', 'October', 'November', 'December']


def year_reading(born, on):
    y, kar, py = n.personal_year(born, on)
    start = _bday(y, born)
    end = _bday(y + 1, born)
    note = " It carries a karmic number, so expect lessons to repeat until learned." if kar else ""
    months = []
    m, yy = start.month, start.year
    for _ in range(12):
        mid = max(date(yy, m, 15), start)
        pm = n.personal_month(born, mid) if mid < end else n.personal_month(born, end - timedelta(days=1))
        months.append({'month': f"{MONTH_NAMES[m - 1]} {yy}", 'number': pm, 'text': MONTH[pm]})
        m += 1
        if m == 13:
            m, yy = 1, yy + 1
    return {'number': py, 'from': start.isoformat(), 'to': (end - timedelta(days=1)).isoformat(), 'karmic': kar,
            'themes': THEMES[py], 'tone': TONE[py], 'text': YEAR[py] + note,
            'detail': tx.YEAR_DETAIL[py], 'months': months}


def month_reading(born, on):
    pm = n.personal_month(born, on)
    return {'number': pm, 'themes': THEMES[pm], 'tone': TONE[pm], 'text': MONTH[pm]}


def day_reading(born, on):
    pd = n.personal_day(born, on)
    return {'number': pd, 'themes': THEMES[pd], 'tone': TONE[pd], 'text': DAY[pd]}


def reading(born, name, on=None, birth_name=None):
    on = on or date.today()
    c = core(born, name, birth_name)
    return {'core': c, 'combinations': combinations(c), 'year': year_reading(born, on),
            'month': month_reading(born, on), 'day': day_reading(born, on),
            'note': "Personal years here start on your birthday, not on 1 January."}


def _selftest():
    b = date(1995, 12, 6)
    c = core(b, 'AAYUSH POUDEL', 'BASUDEV')
    assert c['life_path']['number'] == 33
    assert (c['expression']['number'], c['soul_urge']['number'], c['personality']['number']) == (4, 1, 3)
    assert c['expression']['karmic'] == [13] and c['soul_urge']['karmic'] == [19]
    assert c['expression']['karmic_text'].startswith('Karmic 13') and c['personality']['karmic_text'] == ''
    assert core(date(1970, 1, 1), 'YVONNE TAYLOR')['life_path']['karmic_text'].startswith('Karmic 19')
    assert c['namank']['total'] == 50 and c['namank']['number'] == 5
    assert c['mulank']['number'] == 6 and c['bhagyank']['number'] == 6
    assert c['birth_name']['expression'] == 2
    assert year_reading(b, date(2026, 12, 13))['number'] == 1
    assert year_reading(b, date(2026, 12, 5))['number'] == 9
    assert month_reading(b, date(2027, 1, 15))['number'] == 2
    assert month_reading(b, date(2027, 7, 15))['number'] == 8
    assert day_reading(b, date(2026, 12, 8))['number'] == 3
    # a person with no name still gets dates-only numbers
    assert 'expression' not in core(date(1990, 3, 3), '')
    assert core(date(2000, 2, 29), 'LUCAS MARTIN')['birthday']['number'] == 11
    assert core(date(1985, 9, 22), 'SOFIA ROSSI')['birthday']['number'] == 22
    assert core(date(1995, 12, 6), '')['birthday']['number'] == 6
    assert 'expression' in core(date(1990, 3, 11), 'X Y') and core(date(1990, 3, 11), 'Brynn')['soul_urge']['number'] == 7
    assert year_reading(date(2000, 2, 29), date(2027, 3, 10))['from'] == '2027-03-01'
    lm = year_reading(date(2000, 2, 29), date(2026, 12, 13))['months']
    assert lm[0]['month'] == 'March 2026' and lm[0]['number'] == 8 and lm[-1]['number'] == 7
    assert clean_name("Zoé O'Brien-Smith") == 'ZOE OBRIEN SMITH'
    assert core(date(1990, 3, 3), 'Zoé Dupont')['expression']['number'] == core(date(1990, 3, 3), 'ZOE DUPONT')['expression']['number']
    r = reading(b, 'AAYUSH POUDEL', date(2026, 12, 13))
    assert len(r['year']['months']) == 12 and r['year']['months'][0]['month'] == 'December 2026' and r['year']['months'][0]['number'] == 4
    assert r['year']['months'][-1]['month'] == 'November 2027' and r['year']['months'][-1]['number'] == 3
    assert r['core']['life_path']['profile'] is tx.PROFILE[33] and r['year']['detail'] is tx.YEAR_DETAIL[1]
    assert any('master number' in x for x in r['combinations'])
    for k in list(range(1, 10)) + [11, 22, 33]:
        assert set(tx.PROFILE[k]) == {'strengths', 'watch', 'work', 'love'}
    for k in range(1, 10):
        assert k in YEAR and k in MONTH and k in DAY and k in THEMES
    return 'numerology_reading checks passed'


if __name__ == '__main__':
    print(_selftest())
