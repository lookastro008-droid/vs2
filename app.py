from flask import Flask, render_template, request, jsonify
from datetime import datetime
import pytz

# Import task functions
try:
    from tasks.kalidhinam import kalidhinam_calculation
    kalidhinam_available = True
    print("✅ Kalidhinam module imported successfully")
except ImportError as e:
    kalidhinam_available = False
    print(f"❌ Kalidhinam import error: {e}")
    def kalidhinam_calculation(data):
        return f"Kalidhinam: Calculation failed - {data['day']}/{data['month']}/{data['year']}"

try:
    from tasks.kollavarsham import kollavarsham_calculation
    kollavarsham_available = True
    print("✅ Kollavarsham module imported successfully")
except ImportError as e:
    kollavarsham_available = False
    print(f"❌ Kollavarsham import error: {e}")
    def kollavarsham_calculation(data):
        return f"Kollavarsham: Calculation failed - {data['day']}/{data['month']}/{data['year']}"

try:
    from tasks.shakavarsham import shakavarsham_calculation
    shakavarsham_available = True
    print("✅ Shakavarsham module imported successfully")
except ImportError as e:
    shakavarsham_available = False
    print(f"❌ Shakavarsham import error: {e}")
    def shakavarsham_calculation(data):
        return f"Shakavarsham: Calculation failed - {data['day']}/{data['month']}/{data['year']}"

# Import places data
try:
    from places.places_data import PLACES_DATA
    print("✅ Places data imported successfully")
except ImportError as e:
    print(f"❌ Places data import error: {e}")
    PLACES_DATA = [
        {"name": "Kannur", "lat": 11.8745, "lng": 75.3704, "timezone": "Asia/Kolkata"},
        {"name": "Thiruvananthapuram", "lat": 8.5241, "lng": 76.9366, "timezone": "Asia/Kolkata"}
    ]

app = Flask(__name__)

def get_server_time(timezone_str):
    """Get current SERVER time in specified timezone"""
    try:
        utc_now = datetime.utcnow()
        utc_tz = pytz.utc
        local_tz = pytz.timezone(timezone_str)
        utc_time = utc_tz.localize(utc_now)
        local_time = utc_time.astimezone(local_tz)
       
        hour_12 = local_time.strftime('%I').lstrip('0')
        if hour_12 == '': hour_12 = '12'
       
        return {
            'year': local_time.year, 'month': local_time.month, 'day': local_time.day,
            'hour': hour_12, 'minute': local_time.minute, 'ampm': local_time.strftime('%p'),
            'timezone': timezone_str, 'local_time_24h': local_time.strftime('%H:%M'),
            'local_time_12h': local_time.strftime('%I:%M %p'), 'server_time_utc': utc_now.isoformat(),
            'is_server_time': True
        }
    except Exception as e:
        print(f"Error getting server time: {e}")
        utc_now = datetime.utcnow()
        hour_12 = utc_now.strftime('%I').lstrip('0')
        if hour_12 == '': hour_12 = '12'
       
        return {
            'year': utc_now.year, 'month': utc_now.month, 'day': utc_now.day,
            'hour': hour_12, 'minute': utc_now.minute, 'ampm': utc_now.strftime('%p'),
            'timezone': 'UTC', 'local_time_24h': utc_now.strftime('%H:%M'),
            'local_time_12h': utc_now.strftime('%I:%M %p'), 'server_time_utc': utc_now.isoformat(),
            'is_server_time': True
        }

def convert_to_24h(hour, ampm):
    """Convert 12-hour format to 24-hour format"""
    hour = int(hour)
    if ampm == 'PM' and hour != 12:
        return hour + 12
    elif ampm == 'AM' and hour == 12:
        return 0
    else:
        return hour

@app.route('/')
def index():
    current_year = datetime.utcnow().year
    return render_template('base.html', current_year=current_year, places_data=PLACES_DATA)

@app.route('/search_places')
def search_places():
    query = request.args.get('q', '').lower()
    if query:
        results = [place for place in PLACES_DATA if query in place['name'].lower()]
    else:
        results = PLACES_DATA
    return jsonify(results)

@app.route('/auto_calculate', methods=['POST'])
def auto_calculate():
    """Auto calculate with SERVER time based on selected location"""
    try:
        data = request.json
        place = data.get('place', PLACES_DATA[0])
       
        print(f"Auto calculate called with place: {place['name']}")
       
        # Use SERVER time instead of device time
        server_time_data = get_server_time(place['timezone'])
        hour_24h = convert_to_24h(server_time_data['hour'], server_time_data['ampm'])
       
        # Prepare data for calculation functions
        calculation_data = {
            'year': server_time_data['year'], 'month': server_time_data['month'], 'day': server_time_data['day'],
            'hour_12h': server_time_data['hour'], 'minute': server_time_data['minute'], 'ampm': server_time_data['ampm'],
            'hour_24h': hour_24h, 'place': place, 'timezone': server_time_data['timezone'],
            'latitude': place['lat'], 'longitude': place['lng'], 'local_time_24h': server_time_data['local_time_24h'],
            'local_time_12h': server_time_data['local_time_12h'], 'calculation_type': 'auto', 'time_source': 'server'
        }
       
        print(f"Calling task functions with SERVER time")
        print(f"   - Date: {calculation_data['day']}/{calculation_data['month']}/{calculation_data['year']}")
        print(f"   - Time: {calculation_data['hour_12h']}:{calculation_data['minute']:02d} {calculation_data['ampm']}")
        print(f"   - Location: {calculation_data['place']['name']}")
       
        # Call calculation functions
        kollavarsham_result = kollavarsham_calculation(calculation_data)
        shakavarsham_result = shakavarsham_calculation(calculation_data)
        kalidhinam_result = kalidhinam_calculation(calculation_data)
       
        results = {
            'Kollavarsham': kollavarsham_result,
            'Shakavarsham': shakavarsham_result,
            'Kalidhinam': kalidhinam_result
        }
       
        return jsonify({
            'success': True, 'calculations': results, 'location_used': place,
            'local_time': server_time_data, 'time_source': 'server'
        })
       
    except Exception as e:
        print(f"Error in auto_calculate: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

@app.route('/calculate', methods=['POST'])
def calculate():
    """Calculate horoscope based on form data"""
    try:
        data = request.json
        print(f"Calculate called with form data")
        print(f"   - Date: {data.get('day')}/{data.get('month')}/{data.get('year')}")
        print(f"   - Time: {data.get('hour')}:{data.get('minute')} {data.get('ampm')}")
       
        # Extract form data
        day = data.get('day')
        month = data.get('month')
        year = data.get('year')
        hour = data.get('hour')
        minute = data.get('minute')
        ampm = data.get('ampm')
        place = data.get('place', PLACES_DATA[0])
       
        if not all([day, month, year, hour, minute, ampm]):
            return jsonify({'success': False, 'error': 'All fields are required'})
       
        hour_24h = convert_to_24h(hour, ampm)
        calculation_data = {
            'year': int(year), 'month': int(month), 'day': int(day), 'hour_12h': hour,
            'minute': int(minute), 'ampm': ampm, 'hour_24h': hour_24h, 'place': place,
            'timezone': place.get('timezone', 'Asia/Kolkata'), 'latitude': place.get('lat'),
            'longitude': place.get('lng'), 'calculation_type': 'manual'
        }
       
        print(f"Calling task functions with manual data")
       
        # Call calculation functions
        kollavarsham_result = kollavarsham_calculation(calculation_data)
        shakavarsham_result = shakavarsham_calculation(calculation_data)
        kalidhinam_result = kalidhinam_calculation(calculation_data)
       
        results = {
            'Kollavarsham': kollavarsham_result,
            'Shakavarsham': shakavarsham_result,
            'Kalidhinam': kalidhinam_result
        }
       
        return jsonify({'success': True, 'calculations': results, 'location_used': place})
       
    except Exception as e:
        print(f"Error in calculate: {str(e)}")
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    print("Starting Horoscope App...")
    print(f"Kollavarsham available: {kollavarsham_available}")
    print(f"Shakavarsham available: {shakavarsham_available}")
    print(f"Kalidhinam available: {kalidhinam_available}")
    print("Using SERVER time for all calculations")
    print("Last selected place will be remembered across sessions")
    app.run(debug=True, host='0.0.0.0', port=5000)
