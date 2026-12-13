# Antardasha: Vedic astrology and numerology forecasts

Live site: **https://vedic-forecast.onrender.com**

Antardasha computes a real sidereal Vedic birth chart from a birth date, time and
place, and turns it into plain-language readings: today, this month, the current
chapter of life with a money trend, and a numerology reading that can be set side by
side with the astrology.

Everything is **rule based**. There is no AI model in the loop: every sentence on the
page comes from a written rule applied to computed facts, so any reading can be traced
back to the planetary position, period or number that produced it.

## What the site offers

| Tab or section | What the visitor gets |
| :- | :- |
| **Astrology: today** | A star rating for the day and the reasons behind it, from today's transits against the birth chart (Moon's nakshatra tara, transit houses, Ashtakavarga bindus). |
| **Astrology: this month** | The month ahead, its best and hardest days, and which life areas are lit up. |
| **Astrology: current chapter** | A jargon free overview of the running Vimshottari period, plus a **money trend chart**: six months back and six months ahead, so visitors can check the past half against their own memory before trusting the future half. |
| **Numerology** | Life Path, Expression, Soul Urge, Personality and Birthday numbers with full profiles, karmic debt notes, how the numbers combine, the personal year with month by month detail, and the Indian Mulank, Bhagyank and Namank. Works from the date of birth alone. |
| **Compare** | Astrology and numerology on 11 shared themes, for today, this month and this year: where they agree, where they differ, the reasons from each system, an area by area table and how to use the result. |
| **Five-year forecast** | Shown as "coming soon" while interest is measured. |

## How the engine works

* **Astronomy:** Swiss Ephemeris (`pyswisseph`), Lahiri ayanamsha, mean nodes,
  whole sign houses. Verified against known charts (ascendant, signs, dignities and
  dasha dates match exactly).
* **Time zones:** `places.py` finds the time zone from the coordinates and applies the
  daylight saving rules **in force on the birth date**, which avoids the most common
  cause of wrong charts.
* **Places:** an offline city database (`geonamescache`), so no external API or key.
  Visitors pick a country, then type to search its cities (alphabetical, accent
  insensitive; towns sharing a name are labelled by state or coordinates). Manual
  coordinates are available for anything not listed.
* **Timing:** Vimshottari dasha to the third level, Yogini dasha as a second opinion
  (shown, but not used in the scores).
* **Numerology:** Life Path from every digit (11, 22 and 33 kept), personal year
  starting on the birthday, Y counted as a consonant before a vowel, Pythagorean
  letters for the Western numbers and Chaldean for Namank.

## Files

| File | Role |
| :- | :- |
| `app.py` | Flask server: serves the page and the JSON API below. |
| `index.html` | The whole front end in one file: form, tabs, charts, consent banner and privacy note. |
| `engine.py` | Astronomical core: sidereal longitudes, ascendant, houses, dignities, Vimshottari periods. |
| `places.py` | Countries, cities and historical time zone offsets. |
| `daily.py` | Daily and monthly readings from real transits; Ashtakavarga based scoring. |
| `overview.py` | "Your current chapter": the plain-language life overview. |
| `money_curve.py` | Monthly money index for the six months behind and ahead of today. |
| `timing.py` | Finer timing: the third dasha level and its dates. |
| `yogini.py` | Yogini dasha (8 yoginis, 36 year cycle). |
| `ashtakavarga.py` | Bhinnashtakavarga for the seven planets and Sarvashtakavarga. |
| `strength.py` | Planetary strength, aspects and Ashtakavarga summary. |
| `shadbala.py` | Full six-fold strength through PyJHora when it is installed; otherwise `strength.py` is used. |
| `yogas.py` | Named planetary combinations, graded by strength. |
| `divisional.py` | Divisional charts (vargas) for specific life areas. |
| `exceptions.py` | Special-case rules that override the general ones. |
| `synthesis.py` | Looks for agreement between independent indicators. |
| `signature.py` | "How your life rewards you": earned versus sudden gains. |
| `context.py` | Context derived from the birth date (age, life stage). |
| `interpret.py` | Rule-based text for the longer forecast. |
| `numerology.py` | Numerology calculations. |
| `numerology_reading.py` | Core numbers, personal year, month and day readings. |
| `numerology_texts.py` | The longer numerology profiles and year guidance. |
| `compare.py` | The shared theme vocabulary, verdicts and explanations for the Compare tab. |

## API

All reading endpoints take a JSON body (`POST`) with the birth details, so birth data
never appears in web addresses or server request logs.

| Endpoint | Returns |
| :- | :- |
| `GET /api/countries` | Countries, alphabetical. |
| `GET /api/cities?cc=FR` | Cities of one country, alphabetical, with coordinates. |
| `GET /api/places?q=orl` | Quick place search across all countries. |
| `POST /api/daily` | Today's reading. |
| `POST /api/monthly` | This month's reading. |
| `POST /api/overview` | The current chapter. |
| `POST /api/money_curve` | Money index, six months back and six ahead. |
| `POST /api/forecast` | The full chart and long forecast. |
| `POST /api/numerology` | The numerology reading. |
| `POST /api/compare` | Astrology against numerology for day, month and year. |

## Run it locally

```bash
pip install -r requirements.txt
python app.py
# then open http://localhost:8000
```

## Deployment

Hosted on Render's free tier with automatic deploys from the `main` branch. The free
tier sleeps after a quiet spell, so the first visit afterwards can take up to a
minute to wake the server.

## Privacy

Birth details are used only to compute the reading and are not stored: there is no
database and no account. Google Analytics is loaded **only after the visitor clicks
Accept** on the consent banner; the choice is kept in the visitor's browser for six
months and can be changed from the footer. The full note is on the site under
"Privacy and cookies".

## What this is and isn't

The positions and dates are computed exactly. The **interpretation** belongs to a
symbolic tradition and is not a validated predictive science. A favorable period is
**permission, not delivery**: it describes conditions in which effort tends to pay
off, never a guaranteed outcome. Nothing here replaces medical, legal, financial or
psychological advice. The site says so on the page, and anyone reusing this code is
asked to keep that framing.
