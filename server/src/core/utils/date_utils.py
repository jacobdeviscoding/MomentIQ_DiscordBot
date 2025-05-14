import calendar
from datetime import date, datetime, time, timedelta, timezone
from typing import Optional

import pytz
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.utils.timezone import make_aware, now
from .constants import DJANGO_DEFAULT_DATE_FORMAT


def get_current_time():
    """
    The function `get_current_date` returns the current date in the timezone specified by the current
    timezone setting.
    :return: The function `get_current_date()` returns the current date in the timezone specified by
    `timezone.get_current_timezone()`.
    """
    return timezone.localtime(timezone.now(), timezone=timezone.get_current_timezone())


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


def get_date_days_from_now(days):
    return get_current_time() + timedelta(days=days)


def unix_to_datetime(unix_timestemp: int, date_format=DJANGO_DEFAULT_DATE_FORMAT):
    """
    The function `unix_to_datetime` converts a Unix timestamp to a localized datetime object and returns
    it in a specified date format.

    :param unix_timestemp: The `unix_timestemp` parameter is an integer representing a point in time as
    the number of seconds that have elapsed since the Unix epoch (January 1, 1970, 00:00:00 UTC). This
    function takes a Unix timestamp as input and converts it to a datetime object
    :type unix_timestemp: int
    :param date_format: The `date_format` parameter in the `unix_to_datetime` function is used to
    specify the format in which the localized datetime should be returned as a string. It is set to
    `DJANGO_DEFAULT_DATE_FORMAT` by default, which suggests that it is likely a constant or variable
    defined elsewhere in the
    :return: The function `unix_to_datetime` takes a Unix timestamp as input and converts it to a
    localized datetime object in UTC timezone. It then formats the localized datetime object using the
    specified date format (defaulting to `DJANGO_DEFAULT_DATE_FORMAT`) and returns the formatted
    datetime string.
    """
    dt_object = datetime.fromtimestamp(unix_timestemp)
    localized_datetime = timezone.make_aware(dt_object, pytz.utc)
    return localized_datetime.strftime(date_format)