import calendar
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional

import pytz
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.utils.timezone import make_aware, now

def get_local_datetime(timezone: str | None = None) -> datetime:
    """
    Returns the current time in the specified timezone as a datetime object.

    :param timezone: The timezone to convert to (default: settings.TIME_ZONE)
    :return: A datetime object in the specified timezone
    """
    tz = timezone or settings.TIME_ZONE
    utc_time = now()

    local_tz = pytz.timezone(tz)
    local_time = utc_time.astimezone(local_tz)

    return local_time


def unix_timestamp_to_datetime(unix_timestamp, timezone="America/Los_Angeles"):

    utc_time = datetime.utcfromtimestamp(unix_timestamp).replace(tzinfo=pytz.utc)
    local_timezone = pytz.timezone(timezone)
    localized_time = utc_time.astimezone(local_timezone)

    return localized_time