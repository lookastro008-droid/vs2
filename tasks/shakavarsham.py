from datetime import datetime, timedelta
import astral
from astral.sun import sun
import pytz

# ശകവർഷം ആരംഭിക്കുന്ന തീയതി
SHAKA_EPOCH = datetime(1980, 3, 21)

# ശക മാസങ്ങളുടെ പേരുകളും ദിവസങ്ങളും
SHAKA_MONTHS = [
    (30, 'ചൈത്രം'),
    (31, 'വൈശാഖം'),
    (31, 'ജ്യേഷ്ഠം'),
    (31, 'ആഷാഢം'),
    (31, 'ശ്രാവണം'),
    (31, 'ഭാദ്രപദം'),
    (30, 'ആശ്വിനം'),
    (30, 'കാർത്തികം'),
    (30, 'മാർഗശീർഷം'),
    (30, 'പൗഷം'),
    (30, 'മാഘം'),
    (30, 'ഫാൽഗുനം')  # അധിവർഷത്തിൽ 31
]

def is_shaka_leap_year(shaka_year):
    return (shaka_year % 4) == 0

def get_sunrise_time(latitude, longitude, timezone_str, date):
    try:
        tz = pytz.timezone(timezone_str)
        obs = astral.Observer(latitude=latitude, longitude=longitude)
        s = sun(obs, date=date, tzinfo=tz)
        return s['sunrise']
    except Exception as e:
        print(f"Error calculating sunrise: {e}")
        return None

def adjust_date_by_sunrise(latitude, longitude, timezone_str, input_date, input_time):
    try:
        tz = pytz.timezone(timezone_str)
        input_datetime = datetime.combine(input_date, input_time)
        local_datetime = tz.localize(input_datetime)
        sunrise_time = get_sunrise_time(latitude, longitude, timezone_str, input_date)

        if sunrise_time and local_datetime < sunrise_time:
            return input_date - timedelta(days=1)
        else:
            return input_date
    except Exception as e:
        print(f"Error adjusting date by sunrise: {e}")
        return input_date

def shakavarsham_calculation(data):
    """ശകവർഷം കണക്കാക്കുന്നു - app.py-യ്ക്കായി റൂട്ട്"""
    try:
        # Input dictionaryയിൽ നിന്ന് വിശദാംശങ്ങൾ (robust parsing)
        year = int(data['year'])
        month = int(data['month'])
        day = int(data['day'])
        hour_12h = int(data['hour_12h'])
        minute = int(data['minute'])
        ampm = str(data['ampm']).upper()
        place_data = data['place']
        latitude = place_data['lat']
        longitude = place_data['lng']
        timezone_str = place_data['timezone']

        # 24-hour format conversion (robust)
        if ampm == 'PM' and hour_12h != 12:
            hour_24h = hour_12h + 12
        elif ampm == 'AM' and hour_12h == 12:
            hour_24h = 0
        else:
            hour_24h = hour_12h

        # Create date and time objects
        english_date = f"{year}-{month:02d}-{day:02d}"
        input_date = datetime.strptime(english_date, '%Y-%m-%d').date()
        time_obj = datetime.strptime(f"{hour_24h:02d}:{minute:02d}", '%H:%M').time()

        # ഉദയത്തിന് മുൻപ് തലദിവസം എടുക്കൽ
        adjusted_date = adjust_date_by_sunrise(latitude, longitude, timezone_str, input_date, time_obj)

        adjusted_datetime = datetime.combine(adjusted_date, datetime.min.time())
        delta_days = (adjusted_datetime - SHAKA_EPOCH).days

        base_shaka_year = 1902
        shaka_year = base_shaka_year
        days_remaining = delta_days

        if days_remaining >= 0:
            while days_remaining >= 365:
                days_in_year = 366 if is_shaka_leap_year(shaka_year) else 365
                if days_remaining >= days_in_year:
                    days_remaining -= days_in_year
                    shaka_year += 1
                else:
                    break
        else:
            days_remaining = abs(days_remaining)
            shaka_year = base_shaka_year - 1
            while days_remaining > 0:
                days_in_year = 366 if is_shaka_leap_year(shaka_year) else 365
                if days_remaining >= days_in_year:
                    days_remaining -= days_in_year
                    shaka_year -= 1
                else:
                    days_remaining = days_in_year - days_remaining
                    break

        months = SHAKA_MONTHS.copy()
        if is_shaka_leap_year(shaka_year):
            months[11] = (31, 'ഫാൽഗുനം')

        month_index = 0
        day_in_year = days_remaining
        for days_in_month, month_name in months:
            if day_in_year < days_in_month:
                break
            day_in_year -= days_in_month
            month_index += 1

        shaka_month = months[month_index][1]
        shaka_day = day_in_year + 1

        # DEBUG: Print before manual adjustment
        print(f"DEBUG: adjusted_date={adjusted_date}, CORRECTION_DATE check will run now")

        # MANUAL ADJUSTMENT - **FROM** 1980-04-21 (inclusive) apply -1 day to Shaka day
        CORRECTION_DATE = datetime(1980, 4, 21).date()
        print(f"DEBUG: CORRECTION_DATE={CORRECTION_DATE}, adjusted_date={adjusted_date}")

        # ***Important: change the comparison operator here depending on desired direction***
        # We apply the adjustment for dates >= CORRECTION_DATE (i.e., from 1980-04-21 onwards).
        if adjusted_date >= CORRECTION_DATE:
            print("DEBUG: Applying manual adjustment - subtract 1 from shaka_day")
            shaka_day -= 1

            # If day becomes <= 0, move to previous shaka month (and year if needed)
            if shaka_day <= 0:
                # find current month index in local months list
                month_index = next((i for i, (_, name) in enumerate(months) if name.strip() == shaka_month.strip()), None)
                if month_index is not None:
                    month_index -= 1
                    if month_index < 0:
                        month_index = 11
                        shaka_year -= 1
                        print(f"DEBUG: Moved to previous shaka year: {shaka_year}")

                    days_in_prev_month = months[month_index][0]
                    if month_index == 11 and is_shaka_leap_year(shaka_year):
                        days_in_prev_month = 31

                    shaka_day = days_in_prev_month + shaka_day  # shaka_day is <=0 so this wraps correctly
                    shaka_month = months[month_index][1]
                    print(f"DEBUG: After wrap: shaka_month={shaka_month}, shaka_day={shaka_day}")

        # DEBUG: final result
        print(f"DEBUG: Final Shaka: {shaka_year} {shaka_month} {shaka_day}")

        result = f"ശകവർഷം: {shaka_year} {shaka_month} {shaka_day}"
        return result

    except Exception as e:
        return f"Error: {str(e)}"
