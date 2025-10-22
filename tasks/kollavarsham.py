from datetime import datetime, timedelta
import swisseph as swe
from astral import LocationInfo
from astral.sun import sun
import pytz

# --- Base correction and year ---
BASE_YEAR = 2025
BASE_CORRECTION = -0.7566
AYANAMSA_PER_YEAR = 0.014

# മലയാളം മാസങ്ങൾ
MALAYALAM_MONTHS = [
    (0, 30, 'മേടം'),
    (30, 60, 'ഇടവം'),
    (60, 90, 'മിഥുനം'),
    (90, 120, 'കർക്കടകം'),
    (120, 150, 'ചിങ്ങം'),
    (150, 180, 'കന്നി'),
    (180, 210, 'തുലാം'),
    (210, 240, 'വൃശ്ചികം'),
    (240, 270, 'ധനു'),
    (270, 300, 'മകരം'),
    (300, 330, 'കുംഭം'),
    (330, 360, 'മീനം')
]

def get_dynamic_correction(year):
    """വർഷം അനുസരിച്ച് അയനാംശം കറക്ഷൻ കണക്കാക്കുന്നു"""
    year_diff = year - BASE_YEAR
    return BASE_CORRECTION + (year_diff * AYANAMSA_PER_YEAR)

def get_sunrise_time_local(date_obj, place_name, latitude, longitude, timezone_str):
    """astral ഉപയോഗിച്ച് ലോക്കൽ ടൈമിൽ ഉദയസമയം കണക്കാക്കുന്നു"""
    try:
        loc = LocationInfo(place_name, "Custom", timezone_str, latitude, longitude)
        s = sun(loc.observer, date=date_obj, tzinfo=pytz.timezone(timezone_str))
       
        # ഉദയസമയം (+3 മിനിറ്റ് കൂട്ടുന്നു)
        sunrise_time = s['sunrise'] + timedelta(minutes=3)
        return sunrise_time
    except Exception as e:
        raise e

def get_sun_longitude_with_sunrise(date_obj, input_time, place_name, latitude, longitude, timezone_str):
    """സൂര്യന്റെ നീളം കണക്കാക്കുന്നു (ഉദയസമയവും ഇൻപുട്ട് സമയവും പരിഗണിച്ച്)"""
    try:
        # ഉദയസമയം കണ്ടെത്തുന്നു
        sunrise_time = get_sunrise_time_local(date_obj, place_name, latitude, longitude, timezone_str)
       
        # ഇൻപുട്ട് സമയം കോമ്പൈൻ ചെയ്യുന്നു
        input_datetime = datetime.combine(date_obj, input_time)
       
        # ടൈംസോൺ ഉപയോഗിച്ച് ലോക്കൽ ഡേറ്റ്ടൈം ഉണ്ടാക്കുന്നു
        tz = pytz.timezone(timezone_str)
        input_datetime_local = tz.localize(input_datetime)
        sunrise_time_local = tz.localize(sunrise_time.replace(tzinfo=None))
       
        # പ്രാദേശിക സമയം ഉദയത്തിന് മുൻപേ എങ്കിൽ തലേ ദിവസത്തെ കൊല്ലമാസ ദിനമായി എടുക്കണം
        # ഉദിച്ച ശേഷമേ അന്നത്തേത് കണക്കാക്കാവു
        if input_datetime_local < sunrise_time_local:
            # ഉദയത്തിന് മുമ്പായതിനാൽ തലേ ദിവസം ഉപയോഗിക്കുന്നു
            previous_day = date_obj - timedelta(days=1)
            sunrise_time = get_sunrise_time_local(previous_day, place_name, latitude, longitude, timezone_str)
            calculation_date = previous_day
            used_previous_day = True
        else:
            # ഉദയത്തിന് ശേഷമായതിനാൽ ഇന്നത്തെ തീയതി ഉപയോഗിക്കുന്നു
            calculation_date = date_obj
            used_previous_day = False
       
        # ഉദയസമയത്തിന്റെ JD കണക്കാക്കുന്നു
        jd = swe.julday(sunrise_time.year, sunrise_time.month, sunrise_time.day,
                        sunrise_time.hour + sunrise_time.minute/60.0 + sunrise_time.second/3600.0)
       
        swe.set_topo(longitude, latitude, 0)
       
        flags = swe.FLG_SWIEPH | swe.FLG_SPEED
        sun_pos, _ = swe.calc_ut(jd, swe.SUN, flags)
        ayanamsa = swe.get_ayanamsa(jd)
        correction = get_dynamic_correction(calculation_date.year)
        corrected_ayanamsa = ayanamsa + correction
        nirayana_longitude = (sun_pos[0] - corrected_ayanamsa) % 360
       
        return nirayana_longitude, sunrise_time, calculation_date, used_previous_day
       
    except Exception as e:
        raise e

def find_chingam_start(year, place_name, latitude, longitude, timezone_str):
    """ചിങ്ങമാസം ആരംഭിക്കുന്ന തീയതി കണ്ടുപിടിക്കുന്നു"""
    for day in range(15, 19):  # 15-18 ഓഗസ്റ്റ്
        date_candidate = datetime(year, 8, day)
        # ഡിഫോൾട്ട് സമയം 12:00 PM ആയി എടുക്കുന്നു
        default_time = datetime.strptime('12:00', '%H:%M').time()
        sun_long, _, _, _ = get_sun_longitude_with_sunrise(date_candidate, default_time, place_name, latitude, longitude, timezone_str)
        if 120 <= sun_long < 150:
            return date_candidate
    return datetime(year, 8, 17)

def kollavarsham_calculation(data):
    """ഇംഗ്ലീഷ് തീയതി മലയാളം കൊല്ലവർഷത്തിലേക്ക് മാറ്റുന്നു - app.py-യ്ക്കായി റൂട്ട്"""
    try:
        # Extract data from the input dictionary
        year = data['year']
        month = data['month']
        day = data['day']
        hour_12h = data['hour_12h']
        minute = data['minute']
        ampm = data['ampm']
        place_name = data['place']['name']
        latitude = data['place']['lat']
        longitude = data['place']['lng']
        timezone_str = data['place']['timezone']
       
        # Convert to 24-hour format
        if ampm == 'PM' and hour_12h != '12':
            hour_24h = int(hour_12h) + 12
        elif ampm == 'AM' and hour_12h == '12':
            hour_24h = 0
        else:
            hour_24h = int(hour_12h)
       
        # Create datetime objects
        english_date = f"{year}-{month:02d}-{day:02d}"
        input_time = f"{hour_24h:02d}:{minute:02d}"
       
        date_obj = datetime.strptime(english_date, '%Y-%m-%d')
        time_obj = datetime.strptime(input_time, '%H:%M').time()
       
        sun_longitude, sunrise_time, calculation_date, used_previous_day = get_sun_longitude_with_sunrise(
            date_obj, time_obj, place_name, latitude, longitude, timezone_str
        )

        current_month = None
        day_of_month = 1

        for start, end, month_name in MALAYALAM_MONTHS:
            if start <= sun_longitude < end:
                current_month = month_name
                day_of_month = int((sun_longitude - start)) + 1
                break

        # --- Base kollavarsham ---
        base_year = 2025
        base_kollavarsham = 1201

        chingam_start_current = find_chingam_start(calculation_date.year, place_name, latitude, longitude, timezone_str)
        chingam_start_prev = find_chingam_start(calculation_date.year - 1, place_name, latitude, longitude, timezone_str)

        if calculation_date >= chingam_start_current:
            kollavarsham = base_kollavarsham + (calculation_date.year - base_year)
        else:
            kollavarsham = base_kollavarsham + (calculation_date.year - base_year - 1)

        # --- Manual adjustment for 24/4/2025 to 14/5/2026 ---
        adjustment_start = datetime(2025, 4, 24)
        adjustment_end   = datetime(2026, 5, 14)
        if adjustment_start <= calculation_date <= adjustment_end:
            day_of_month += 1  # 1 ദിവസം കൂട്ടുന്നു

        result = f"കൊല്ലവർഷം: {kollavarsham} {current_month} {day_of_month}"
        return result

    except Exception as e:
        return f"Error: {str(e)}"

# Initialize swisseph
swe.set_ephe_path()
