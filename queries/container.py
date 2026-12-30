from flask import session
from dataclasses import dataclass
from .activity_queries import ActivityQueries
from .channels_queries import ChannelQueries
from .overview_queries import OverviewQueries
from .records_queries import RecordQueries
from .trends_queries import TrendQueries
from .videos_queries import VideoQueries
from .base_queries import BaseQueries
from .query_connection import db

@dataclass(frozen=True)
class Queries:
    activity: ActivityQueries
    channels: ChannelQueries
    overview: OverviewQueries
    records: RecordQueries
    trends: TrendQueries
    videos: VideoQueries
    base: BaseQueries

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
