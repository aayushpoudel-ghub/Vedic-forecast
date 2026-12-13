"""
Antardasha — Five-Year Vedic Forecast
A small Flask server. The user enters only date, time, and place;
coordinates and the historically-correct timezone are computed internally.

Run:
    pip install -r requirements.txt
    python app.py
    open http://localhost:8000
"""
from flask import Flask, request, jsonify, send_from_directory
import engine, interpret, places
import os

app = Flask(__name__, static_folder='.')

@app.route('/')
def home():
    return send_from_directory('.', 'index.html')

@app.route('/api/countries')
def countries():
    return jsonify(places.list_countries())

@app.route('/api/cities')
def cities():
    cc = request.args.get('cc', '')
    return jsonify(places.cities_in(cc))

@app.route('/api/places')
def place_search():
    q = request.args.get('q', '')
    return jsonify(places.search_places(q))

@app.route('/api/daily', methods=['POST'])
def daily():
    d = request.get_json()
    try:
        import daily as daily_mod
        chart = engine.compute_from_place(
            int(d['year']), int(d['month']), int(d['day']),
            int(d['hour']), int(d['minute']),
            float(d['lat']), float(d['lon']))
        moon = chart['planets']['Moon']['lon']
        asc = chart['ascendant']['lon']
        md = chart['current_mahadasha']
        r = daily_mod.daily_reading(moon, asc, md, chart=chart)
        lines = daily_mod.daily_text(r)
        return jsonify({'stars': r['stars'], 'lines': lines, 'date': r['date'],
                        'love': r['love_stars'], 'money': r['money_stars'],
                        'work': r['work_stars'], 'mood': r['mood_stars'],
                        'ascendant': chart['ascendant']['sign'], 'moon_sign': chart['planets']['Moon']['sign']})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/monthly', methods=['POST'])
def monthly():
    d = request.get_json()
    try:
        import daily as daily_mod
        chart = engine.compute_from_place(
            int(d['year']), int(d['month']), int(d['day']),
            int(d['hour']), int(d['minute']),
            float(d['lat']), float(d['lon']))
        moon = chart['planets']['Moon']['lon']
        asc = chart['ascendant']['lon']
        md = chart['current_mahadasha']
        mr = daily_mod.monthly_reading(moon, asc, md, chart=chart)
        text = daily_mod.monthly_text(mr, md)
        return jsonify({'avg_stars': mr['avg_stars'], 'text': text,
                        'love': mr['love_stars'], 'money': mr['money_stars'], 'work': mr['work_stars'],
                        'best_days': mr['best_days'], 'hard_days': mr['hard_days'],
                        'month': mr['month'], 'year': mr['year']})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/overview', methods=['POST'])
def overview():
    d = request.get_json()
    try:
        import overview as ov, strength as st_mod, synthesis as syn_mod, exceptions as exc_mod, context as ctx_mod
        chart = engine.compute_from_place(
            int(d['year']), int(d['month']), int(d['day']),
            int(d['hour']), int(d['minute']),
            float(d['lat']), float(d['lon']))
        st = st_mod.planet_strength(chart)
        syn = syn_mod.full_synthesis(chart, st)
        excs = exc_mod.check_exceptions(chart, st)
        syn = exc_mod.apply_exceptions(syn, excs)
        life_ctx = ctx_mod.derive_context(chart)
        text = ov.current_chapter(chart, st, syn, life_ctx)
        return jsonify({'text': text})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/forecast', methods=['POST'])
def forecast():
    d = request.get_json()
    try:
        chart = engine.compute_from_place(
            int(d['year']), int(d['month']), int(d['day']),
            int(d['hour']), int(d['minute']),
            float(d['lat']), float(d['lon'])
        )
        sections = interpret.interpret(chart)
        for pl in chart['planets'].values():
            pl.pop('lon', None)
        chart['ascendant'].pop('lon', None)
        return jsonify({'chart': chart, 'sections': sections})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/money_curve', methods=['POST'])
def money_curve_api():
    """Monthly money index: six months back, this month, six months ahead."""
    d = request.get_json()
    try:
        import money_curve as mc
        chart = engine.compute_from_place(
            int(d['year']), int(d['month']), int(d['day']),
            int(d['hour']), int(d['minute']),
            float(d['lat']), float(d['lon']))
        return jsonify({'months': mc.money_curve(chart)})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/numerology', methods=['POST'])
def numerology_api():
    """Needs only the birth date; the name is optional (it unlocks the name numbers)."""
    d = request.get_json()
    try:
        import numerology_reading as nr
        from datetime import date
        born = date(int(d['year']), int(d['month']), int(d['day']))
        return jsonify(nr.reading(born, d.get('name', ''), birth_name=d.get('birth_name', '')))
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/compare', methods=['POST'])
def compare_api():
    """Astrology against numerology for today, this month and this personal year."""
    d = request.get_json()
    try:
        import compare as cmp
        from datetime import date
        chart = engine.compute_from_place(
            int(d['year']), int(d['month']), int(d['day']),
            int(d['hour']), int(d['minute']),
            float(d['lat']), float(d['lon']))
        born = date(int(d['year']), int(d['month']), int(d['day']))
        today = date.today()
        day = cmp.explain_day(chart, born, today)
        month = cmp.explain_month(chart, born, today.year, today.month)
        year = cmp.explain_year(chart, born, today)
        def pack(r, label):
            return {'label': label, 'verdict': r['verdict'], 'summary': r['summary'],
                    'numerology_number': r['numerology']['number'], 'astro_says': r['astro_says'],
                    'num_says': r['num_says'], 'areas': r['areas'], 'how': r['how']}
        out = {'day': pack(day, today.strftime('%d %B %Y').lstrip('0')),
               'month': pack(month, today.strftime('%B %Y')),
               'year': pack(year, '')}
        out['month']['best_days'] = month['astro']['best_days']
        out['month']['hard_days'] = month['astro']['hard_days']
        out['year']['from'], out['year']['to'] = year['from'], year['to']
        return jsonify(out)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    print(f"\n  Antardasha running -> http://localhost:{port}\n")
    app.run(host='0.0.0.0', port=port, debug=False)
