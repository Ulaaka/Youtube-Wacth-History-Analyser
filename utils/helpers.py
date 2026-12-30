import random, re, hmac
import pandas as pd

from decouple import config
from flask import session, current_app
from dataclasses import dataclass
from django.template.loader import render_to_string
from django.core.mail import EmailMessage

from queries.activity_queries import ActivityQueries
from queries.channels_queries import ChannelQueries
#from queries.forecast_queries import ForecastQueries
from queries.overview_queries import OverviewQueries
from queries.records_queries import RecordQueries
from queries.trends_queries import TrendQueries
from queries.videos_queries import VideoQueries
from queries.base_queries import BaseQueries
from queries.query_connection import db
@dataclass(frozen=True)
class Queries:
    activity: ActivityQueries
    channels: ChannelQueries
    overview: OverviewQueries
    records: RecordQueries
    trends: TrendQueries
    videos: VideoQueries
    base: BaseQueries

def create_id_name(page_name):
    """
    Creates id names given the page name
    """
    visual_types = [
        "date_range",
        "dropdown",
        "graph",
        "slider",
        "scroll",
        "download_button",
        "download",
        "blocks",
        "table",
        "search",
        "accordion",
    ]
    return {i: f"i_{page_name}_{i}" for i in visual_types}

def build_queries(db, user_id):
    return Queries(
        activity=ActivityQueries(db, user_id),
        channels=ChannelQueries(db, user_id),
        overview=OverviewQueries(db, user_id),
        records=RecordQueries(db, user_id),
        trends=TrendQueries(db, user_id),
        videos=VideoQueries(db, user_id),
        base=BaseQueries(db, user_id)
    )

def get_query():
    user_info = session.get("user_info")
    return build_queries(db, user_info[-1])

def check_email_validity(email):
    """
    Checks the validity of the input email

    Inspired from:
    """
    regex = r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,7}"

    if re.fullmatch(regex, email):
        return True
    return False

def check_password_safety(password):
    """
    Checks the composition of the password given the requirement

    /requirement/
    (The password must be at least 8 characters and should include a combination of numbers,
    letters and special characters (!$@%))
    """

    if len(password) >= 8 and re.search(r"\d", password) and re.search(r"[A-Za-z]", password) and re.search(r"[!$@%]", password):
        return True
    else:
        return False

def generate_random_digits(digits_size):
    """
    Generates random digits for user authentication for two factor verification
    :param digits_size: the size of confirmation code
    :return: random confirmation code as a string
    """
    digits_string = ''
    for i in range(digits_size):
        number = random.randint(0, 9)
        digits_string+=str(number)

    return digits_string

def send_reset_digits(digits_size, user_email, username):
    """
    Sends random confirmation code of dynamic size to the user's registered email
    Inspired from:

    :param digits_size: the number of digits to send
    :return: the sent random code
    """
    try:

        number = generate_random_digits(digits_size)
        subject = "Reset Password"
        html_message = render_to_string('reset_form.html', {
            'username': username,
            'site_name': 'Youtube Watch History Analyser',
            'number': number
        })

        email = EmailMessage(
            subject=subject,
            body=html_message,
            from_email=config('EMAIL_HOST_USER'),
            to=[user_email]
        )
        email.content_subtype = 'html'
        email.send()
        return number
    except Exception as e:
        print(e)
        return None

def hash_code(email, code):
    key = str(current_app.secret_key).encode()
    return hmac.new(key, f"{email}:{code}".encode(), "sha256").hexdigest()

def week_and_day(d):
    jan1 = pd.Timestamp(d.year, 1, 1)
    return (d - jan1 + pd.Timedelta(days=jan1.weekday())).days // 7, d.weekday()

def timestamp_formatter(mins):
    if mins < 60:
        return f"{mins} mins"
    else:
        hours = mins // 60
        remain = mins - (hours * 60)
        return f"{hours} H {remain} M"
