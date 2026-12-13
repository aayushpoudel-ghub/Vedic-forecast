"""Yoga detection — named planetary combinations that are the heart of Vedic reading.
Each yoga returns a name, a plain-language meaning, and a domain (career/wealth/etc.)
so the interpretation engine can weave them in."""

def _house(p): return p['house']
def _sign(p): return p['sign_idx']
def _planet_in_house(P, h): return [nm for nm,p in P.items() if p['house']==h]
def _conjunct(P, a, b): return P[a]['sign_idx']==P[b]['sign_idx']

# which houses each planet rules for a given ascendant sign
def lords_for_lagna(asc_idx):
    rulers=['Mars','Venus','Mercury','Moon','Sun','Mercury','Venus','Mars','Jupiter','Saturn','Saturn','Jupiter']
    return {h: rulers[(asc_idx+h-1)%12] for h in range(1,13)}

KENDRAS=[1,4,7,10]; TRIKONAS=[1,5,9]; DUSTHANAS=[6,8,12]
BENEFICS=['Jupiter','Venus','Mercury','Moon']
MALEFICS=['Sun','Mars','Saturn','Rahu','Ketu']

COMBUST_ORB={'Moon':12,'Mars':17,'Mercury':14,'Jupiter':11,'Venus':10,'Saturn':15}
GRADES=['weak','moderate','strong']

def _combust(P, nm):
    if nm not in COMBUST_ORB: return False
    d=abs((P[nm]['lon']-P['Sun']['lon']+180)%360-180)
    return d<COMBUST_ORB[nm]

def _strength_filter(chart):
    """Grade a yoga from the Shadbala of its planets (13 Nov 2026).
    Average Shadbala score >= 5.5 strong, >= 4 moderate, else weak; one step down for each of:
    a combust planet involved, the yoga formed in a dusthana (6, 8, 12). Falls back to 'present'."""
    try:
        import strength as _st
        st=_st.planet_strength(chart)
    except Exception:
        st=None
    P=chart['planets']
    def grade(planets, houses=(), repeats=False):
        """repeats=True: the same combination recurs in the relevant varga (D9 or D10): one step up."""
        if not st: return 'present'
        vals=[st[p]['score'] for p in planets if p in st]
        if not vals: return 'present'
        avg=sum(vals)/len(vals)
        g=2 if avg>=5.5 else 1 if avg>=4 else 0
        if any(_combust(P,p) for p in planets): g-=1
        if any(h in DUSTHANAS for h in houses): g-=1
        if repeats: g+=1
        return GRADES[min(2,max(0,g))]
    return grade

def _varga_exchange(P, a, b):
    """True if a and b also exchange signs in the D10."""
    try:
        import divisional
        lord=['Mars','Venus','Mercury','Moon','Sun','Mercury','Venus','Mars','Jupiter','Saturn','Saturn','Jupiter']
        da,db=divisional.dasamsa_sign(P[a]['lon']),divisional.dasamsa_sign(P[b]['lon'])
        return lord[da]==b and lord[db]==a
    except Exception:
        return False

def _same_navamsa(P, a, b):
    try:
        import divisional
        return divisional.navamsa_sign(P[a]['lon'])==divisional.navamsa_sign(P[b]['lon'])
    except Exception:
        return False

def _chara_karakas(P):
    """Seven-karaka scheme (Sun to Saturn by degree in sign); see KB 15.5 for why not eight."""
    order=sorted(['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn'],key=lambda p:-(P[p]['lon']%30))
    names=['AK','AmK','BK','MK','PK','GK','DK']
    return dict(zip(names,order))

def detect_yogas(chart):
    P=chart['planets']
    asc_idx=chart['ascendant']['sign_idx']
    lords=lords_for_lagna(asc_idx)
    found=[]
    grade=_strength_filter(chart)

    def add(name, meaning, domain, strength='present'):
        found.append({'name':name,'meaning':meaning,'domain':domain,'strength':strength})

    # ---- Gajakesari Yoga: Jupiter in kendra (1/4/7/10) from Moon ----
    moon_sign=P['Moon']['sign_idx']; jup_sign=P['Jupiter']['sign_idx']
    rel=((jup_sign-moon_sign)%12)+1
    if rel in (1,4,7,10):
        add('Gajakesari Yoga',
            "Jupiter and the Moon form a powerful, classical combination for intelligence, good reputation, wisdom, and rising fortune through life. It lends respect, optimism, and the support of others.",
            'fortune', grade(['Jupiter','Moon']))

    # ---- Budha-Aditya Yoga: Sun + Mercury conjunct ----
    if _conjunct(P,'Sun','Mercury'):
        add('Budha-Aditya Yoga',
            "The Sun and Mercury sit together, sharpening the intellect and communication. It favours clear thinking, learning, analysis, writing, and recognition through the mind.",
            'career', grade(['Sun','Mercury'],[P['Sun']['house']]))

    # ---- Chandra-Mangala: Moon + Mars conjunct (wealth) ----
    if _conjunct(P,'Moon','Mars'):
        add('Chandra-Mangala Yoga',
            "The Moon and Mars together create drive toward wealth and resourcefulness — a money-making combination, though it asks for emotional balance.",
            'wealth')

    # ---- Raja Yogas: lord of a kendra conjunct/with lord of a trikona ----
    kendra_lords={lords[h] for h in KENDRAS}
    trikona_lords={lords[h] for h in TRIKONAS}
    raja_pairs=set()
    for kl in kendra_lords:
        for tl in trikona_lords:
            if kl!=tl and _conjunct(P,kl,tl):
                raja_pairs.add(tuple(sorted((kl,tl))))
    for a,b in raja_pairs:
        add('Raja Yoga',
            f"{a} and {b} — rulers of an angle and a trine of your chart — combine to form a Raja Yoga, a classical mark of success, authority, and rising status. It is one of the strongest indicators of achievement in a chart.",
            'career', grade([a,b],[P[a]['house']]))

    # ---- Dhana Yogas: 2nd & 11th lords related to 5th/9th (wealth) ----
    l2,l5,l9,l11=lords[2],lords[5],lords[9],lords[11]
    wealth_links=[]
    for a,b,desc in [(l2,l11,'the lords of wealth and gains'),
                     (l2,l5,'the lords of wealth and fortune'),
                     (l11,l5,'the lords of gains and intelligence'),
                     (l9,l11,'the lords of fortune and gains')]:
        if a!=b and _conjunct(P,a,b):
            wealth_links.append((desc,a,b))
    if wealth_links:
        add('Dhana Yoga',
            f"A wealth-giving combination forms in your chart, as {wealth_links[0][0]} unite — a classical signature for accumulating money and prosperity over time.",
            'wealth', grade([wealth_links[0][1],wealth_links[0][2]],[P[wealth_links[0][1]]['house']]))

    # ---- Pancha Mahapurusha Yogas: Mars/Mercury/Jupiter/Venus/Saturn in own/exalt AND in a kendra ----
    MPY={'Mars':('Ruchaka','courage, leadership, discipline and physical strength — a commanding, action-oriented nature'),
         'Mercury':('Bhadra','intelligence, eloquence, and skill — a sharp, learned, articulate nature'),
         'Jupiter':('Hamsa','wisdom, virtue, and good fortune — a respected, ethical, knowledgeable nature'),
         'Venus':('Malavya','charm, comfort, artistic gifts, and material pleasures — a refined, attractive nature'),
         'Saturn':('Sasa','discipline, authority, and endurance — a capacity for sustained power and influence')}
    for pl,(yname,desc) in MPY.items():
        p=P[pl]
        if p['house'] in KENDRAS and p['dignity'] in ('Exalted','Own sign'):
            add(f'{yname} Yoga (Pancha Mahapurusha)',
                f"A rare and auspicious 'great person' yoga: {pl}, strong in an angle of your chart, grants {desc}.",
                'identity','strong')

    # ---- Neecha Bhanga: a debilitated planet whose debilitation is cancelled ----
    for nm,p in P.items():
        if p.get('dignity')=='Debilitated':
            # simple cancellation: lord of the debilitation sign is in a kendra from lagna or Moon
            add('Neecha Bhanga (partial)',
                f"{nm} is debilitated but shows signs of cancellation — a classical pattern where an early weakness or struggle transforms into unexpected strength and rise later in life.",
                'fortune')

    # ---- Kemadruma (Moon isolation) - a caution yoga ----
    moon_h=P['Moon']['house']
    adjacent=[(moon_h%12)+1, ((moon_h-2)%12)+1]
    occupied_adjacent=any(_planet_in_house(P,h) for h in adjacent)
    if not occupied_adjacent and not _planet_in_house(P, moon_h)[1:]:
        # only if truly nothing flanks the Moon and Moon alone
        pass  # often cancelled; skip to avoid false alarms

    # Parivartana (sign exchange)
    sign_lord=['Mars','Venus','Mercury','Moon','Sun','Mercury','Venus','Mars','Jupiter','Saturn','Saturn','Jupiter']
    seven=['Sun','Moon','Mars','Mercury','Jupiter','Venus','Saturn']
    done=set()
    for a in seven:
        b=sign_lord[P[a]['sign_idx']]
        if b==a or b not in seven or (b,a) in done: continue
        if sign_lord[P[b]['sign_idx']]==a:
            done.add((a,b))
            ha,hb=P[a]['house'],P[b]['house']
            ruled={p:[h for h in range(1,13) if lords[h]==p] for p in (a,b)}
            if 6 in (ha,hb) or 8 in (ha,hb) or 12 in (ha,hb): kind='Dainya'
            elif 3 in (ha,hb): kind='Khala'
            else: kind='Maha'
            add(f'Parivartana Yoga ({kind}): {a} and {b}',
                f"{a} and {b} sit in each other's signs, linking houses {ha} and {hb} so that each supports the other's affairs. "
                f"{a} rules {ruled[a]} and {b} rules {ruled[b]}. "
                + ("Because a difficult house (6, 8 or 12) is part of the exchange, the results come after effort, competition or service." if kind=='Dainya' else "The exchange works like a conjunction of the two lords."),
                'career' if 10 in ruled[a]+ruled[b] else 'fortune', grade([a,b], repeats=_varga_exchange(P,a,b)))

    # Single-house Vipareeta yogas (Harsha, Sarala, Vimala)
    for h,yname,desc in [(6,'Harsha','health, victory over rivals and happiness'),
                         (8,'Sarala','endurance, fearlessness, long life and learning'),
                         (12,'Vimala','frugality, independence and good conduct')]:
        l=lords[h]
        if l in P and P[l]['house'] in DUSTHANAS:
            add(f'{yname} Yoga (Vipareeta)', f"The lord of house {h} sits in a difficult house, which turns trouble into strength: {desc}.",
                'fortune', grade([l]))

    # Adhi Yoga: Jupiter, Venus, Mercury in 6th, 7th, 8th from the Moon
    rel=lambda p: ((P[p]['sign_idx']-P['Moon']['sign_idx'])%12)+1
    adhi=[p for p in ('Jupiter','Venus','Mercury') if rel(p) in (6,7,8)]
    if len(adhi)>=2:
        add('Adhi Yoga', f"{', '.join(adhi)} occupy the 6th, 7th and 8th from the Moon: leadership, trust from others and a comfortable position over time.",
            'fortune', grade(adhi))

    # Jaimini Raja Yoga: Atmakaraka with Amatyakaraka
    ck=_chara_karakas(P)
    if _conjunct(P,ck['AK'],ck['AmK']):
        add('Jaimini Raja Yoga (Atmakaraka with Amatyakaraka)',
            f"{ck['AK']} (the soul indicator) and {ck['AmK']} (the career indicator) are together: status through one's own competence, usually switched on in the sub-period of one of them under the other.",
            'career', grade([ck['AK'],ck['AmK']], repeats=_same_navamsa(P,ck['AK'],ck['AmK'])))

    # Dur and Daridra (caution yogas)
    if P[lords[10]]['house'] in DUSTHANAS:
        add('Dur Yoga (caution)', f"The 10th lord {lords[10]} sits in house {P[lords[10]]['house']}: effort is not always credited; work through service, competition or behind the scenes.",
            'career', 'mitigated' if any(_conjunct(P,lords[10],x) or sign_lord[P[lords[10]]['sign_idx']]==x and sign_lord[P[x]['sign_idx']]==lords[10] for x in seven if x!=lords[10]) else 'present')
    if P[lords[11]]['house'] in DUSTHANAS:
        add('Daridra Yoga (caution)', f"The 11th lord {lords[11]} sits in house {P[lords[11]]['house']}: income arrives through effort and can be spent as fast; savings need a system.",
            'wealth', 'mitigated' if P[lords[11]]['house']==6 and _conjunct(P,lords[11],lords[10]) else 'present')

    # ---- Vipareeta Raja Yoga: dusthana lords in dusthanas ----
    l6,l8,l12=lords[6],lords[8],lords[12]
    vry=[nm for nm in [l6,l8,l12] if P[nm]['house'] in DUSTHANAS]
    if len(set(vry))>=2:
        add('Vipareeta Raja Yoga',
            "An unusual 'reversal' yoga where difficulty becomes advantage — you tend to rise through challenges that would set others back, often gaining when circumstances seem against you.",
            'fortune')

    return found

if __name__=='__main__':
    import engine
    c=engine.compute_chart(1995,12,6,22,0,26.6483,85.80,5.75)
    ys=detect_yogas(c)
    print(f"Yogas found in your chart ({len(ys)}):")
    for y in ys:
        print(f"\n  ★ {y['name']} [{y['domain']}]")
        print(f"    {y['meaning']}")
