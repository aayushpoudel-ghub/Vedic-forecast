"""Offline place lookup: place name -> coordinates + historical timezone offset.
Uses geonamescache (bundled city DB, no internet) + timezonefinder + pytz."""
import geonamescache
from timezonefinder import TimezoneFinder
import pytz
from datetime import datetime
import unicodedata
from collections import Counter

_gc = geonamescache.GeonamesCache()
_cities = _gc.get_cities()
_countries = _gc.get_countries()
_tf = TimezoneFinder()

# Build a fast search list once
_CITY_LIST = []
for c in _cities.values():
    cc = c.get('countrycode', '')
    country = _countries.get(cc, {}).get('name', cc)
    _CITY_LIST.append({
        'name': c['name'],
        'country': country,
        'cc': cc,
        'lat': c['latitude'],
        'lon': c['longitude'],
        'pop': c.get('population', 0),
        'admin1': c.get('admin1code', '')
    })

def list_countries():
    """All countries that have at least one city, alphabetical."""
    seen = {}
    for c in _CITY_LIST:
        if c['cc'] and c['cc'] not in seen:
            seen[c['cc']] = c['country']
    return sorted([{'cc': k, 'name': v} for k, v in seen.items()], key=lambda x: x['name'])

def _sort_key(name):
    """Alphabetical, ignoring accents and case (so Évry sorts with E)."""
    return unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().casefold()


def _coords(lat, lon):
    return f"{abs(lat):.1f}°{'N' if lat >= 0 else 'S'}, {abs(lon):.1f}°{'E' if lon >= 0 else 'W'}"


def cities_in(cc):
    """All cities for a country code, in alphabetical order, with coordinates.
    Two towns with the same name get the state code (when it is letters, as in the US)
    or their coordinates added, so they can be told apart."""
    out = [c for c in _CITY_LIST if c['cc'] == cc]
    dup = {k for k, v in Counter(c['name'] for c in out).items() if v > 1}
    res = []
    for c in out:
        label = c['name']
        if label in dup:
            a = c['admin1']
            label = f"{label}, {a}" if a and a.isalpha() else f"{label} ({_coords(c['lat'], c['lon'])})"
        res.append({'label': label, 'lat': c['lat'], 'lon': c['lon'], '_k': (_sort_key(label), -c['pop'])})
    again = {k for k, v in Counter(c['label'] for c in res).items() if v > 1}
    for c in res:
        if c['label'] in again:
            c['label'] = f"{c['label']} ({_coords(c['lat'], c['lon'])})"
            c['_k'] = (_sort_key(c['label']), c['_k'][1])
    res.sort(key=lambda c: c['_k'])
    for c in res:
        del c['_k']
    return res

def search_places(query, limit=8):
    """Return matching cities for an autocomplete box, best/biggest first."""
    q = query.strip().lower()
    if len(q) < 2:
        return []
    starts = [c for c in _CITY_LIST if c['name'].lower().startswith(q)]
    contains = [c for c in _CITY_LIST if q in c['name'].lower() and not c['name'].lower().startswith(q)]
    starts.sort(key=lambda c: -c['pop'])
    contains.sort(key=lambda c: -c['pop'])
    out = (starts + contains)[:limit]
    return [{'label': f"{c['name']}, {c['country']}", 'lat': c['lat'], 'lon': c['lon']} for c in out]

def offset_for(lat, lon, year, month, day, hour, minute):
    """Return the historically-correct UTC offset (in hours) for a place & datetime."""
    tzname = _tf.timezone_at(lat=lat, lng=lon)
    if not tzname:
        tzname = _tf.closest_timezone_at(lat=lat, lng=lon) or 'UTC'
    tz = pytz.timezone(tzname)
    dt = tz.localize(datetime(year, month, day, hour, minute))
    off = dt.utcoffset()
    return off.total_seconds()/3600.0, tzname

if __name__ == '__main__':
    print(search_places('kathm'))
    print(search_places('marr'))
    print(offset_for(26.6483, 85.80, 1995, 12, 6, 22, 0))
    print(offset_for(31.63, -7.98, 2002, 6, 6, 23, 0))
