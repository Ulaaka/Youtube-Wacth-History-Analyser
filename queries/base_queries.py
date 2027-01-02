import numpy as np
from nltk.corpus import stopwords
from .cache import load_history, update_cache

class BaseQueries:

    USER_FILTER = "user_id = ?"

    def __init__(self, db, user_id):
        """
        Constructor for database querying class
        """

        self.stop_words = set(stopwords.words('english'))

        # additional stopwords for better filtering
        self.stop_words.update([
            'music', 'audio', 'lyrics', 'lyric', 'trailer', 'teaser', 'clip', 'clips',
            'live', 'stream', 'vod', 'highlights', 'compilation', 'version', 'remix',
            'visualizer', 'subtitles', 'sub', 'eng', '4k', '1080p', '60fps', 'part', 'pt',
            'shorts', 'video', 'videos' 'official', 'ft', 'short'
            'best', 'top', 'ever', 'vs', 'get', 'got', 'one', 'first', 'last',
            'make', 'made', 'like', 'back', 'go', 'going', 'new', 'day', 'time',
            'really', 'actually', 'even', 'still', 'way', 'every', 'people',
            'http', 'https', 'www', 'com', 'youtube', 'youtubeshorts', 'fyp', 'viral',
            'бас', 'л', 'ч', 'гэж', 'гэсэн', 'байна', 'байгаа', 'болон', 'нэг',
            'миний', 'чи', 'би', 'та', 'ямар', 'яаж', 'дээр', 'шүү', 'даа', 'дээ',
        ])

        self.db = db
        self.con = db.con.cursor()
        self.user_id = user_id
        self.month_order = ['January', 'February', 'March', 'April', 'May', 'June',
                    'July', 'August', 'September', 'October', 'November', 'December']

    @property
    def history_table(self):
        return load_history(self.db, self.user_id)

    @property
    def videos_table(self):
        sql = "SELECT video_url, video_type, video_category, video_length FROM videos_store"
        result = self.con.execute(sql).fetchall()
        return {row[0]: row[1:] for row in result}

    def insert_history(self, history_list):
        """
        Inserts parsed info into database
        """

        if len(history_list) != 0:
            try:
                sql = """INSERT OR IGNORE INTO watch_history (user_id, video_url, video_name, video_type, video_category, video_length, channel_url, channel_name, time_stamp) VALUES (?,?,?,?,?,?,?,?,?)"""
                self.con.executemany(sql, history_list)
                update_cache(self.user_id)
            except Exception as e:
                raise e
        else:
            pass

    def insert_videos(self, videos_list):
        """
        Inserts parsed info into videos table (should not contain user_id)
        """
        # store each video only once
        stored = self.videos_table
        videos_list = list({video[0]: video for video in videos_list if video[0] not in stored}.values())

        if len(videos_list) != 0:
            try:
                sql = """INSERT INTO videos_store (video_url, video_name, video_type, video_category, video_length, channel_url, channel_name, time_stamp) VALUES (?,?,?,?,?,?,?,?)"""
                self.con.executemany(sql, videos_list)
            except Exception as e:
                raise e
        else:
            pass

    def date_range_handler(self, lower_range=None, upper_range=None, as_dataframe=False):
        """
        Builds a WHERE clause that always filters by the current user, plus the optional date range
        :param lower_range: lower boundary of date range
        :param upper_range: upper boundary of data range
        :param as_dataframe: if want to return as dataframe or not
        :return df: when as_dataframe is set to True, returns the filtered df
        :return time_query, params: string to use into a sql statement and parameters needed to execute
        """
        conditions = [self.USER_FILTER]
        params = [self.user_id]

        if lower_range:
            conditions.append("time_stamp >= ?")
            params.append(lower_range)

        if upper_range:
            conditions.append("time_stamp <= ?")
            params.append(upper_range)

        time_query = f"WHERE {' AND '.join(conditions)}"

        if as_dataframe:
            query = "SELECT * FROM watch_history " + time_query
            return self.con.execute(query, params).df().drop(columns = "user_id")

        return time_query, params

    def add_index_col(self, df, video_limit=None):
        """
        Adds index column to a dataframe to show it in the tables
        :param df: Dataframe to modify
        :param video_limit: If given, limits number of videos to return
        :return df: Dataframe adjusted to the given args
        """
        df.index = np.arange(1, len(df) + 1)
        if video_limit:
            return df.reset_index().head(video_limit)
        return df.reset_index()

    def create_session_groups(self, df):
        """
        Group df by watching session (no more than 20mins gap)
        """
        THRESHOLD = 20
        df = df.sort_values("time_stamp", ascending=True)

        df["diff_mins"] = (df["time_stamp"].diff().dt.total_seconds() / 60).fillna(0)
        df["group"] = (df["diff_mins"] > THRESHOLD).cumsum()

        return df

    def first_day(self):
        """
        Finds the first recorded day (None if the user has no history)
        """

        sql_first_date = f"SELECT MIN(time_stamp) FROM watch_history WHERE {self.USER_FILTER}"
        first_day = self.con.execute(sql_first_date, [self.user_id]).fetchone()[0]
        return first_day.date() if first_day else None

    def last_day(self):
        """
        Finds the last recorded day (None if the user has no history)
        """

        sql_last_date = f"SELECT MAX(time_stamp) FROM watch_history WHERE {self.USER_FILTER}"
        last_date = self.con.execute(sql_last_date, [self.user_id]).fetchone()[0]
        return last_date.date() if last_date else None

    def last_year(self):
        """
        Finds the last year recorded
        """

        sql_last_date = f"SELECT YEAR(MAX(time_stamp)) FROM watch_history WHERE {self.USER_FILTER}"
        last_year = self.con.execute(sql_last_date, [self.user_id]).fetchone()[0]
        return last_year

    def all_years(self):
        """
        Finds all yeas found in watch history and returned as sorted
        """

        sql_last_date = f"""
            SELECT DISTINCT YEAR(time_stamp) FROM watch_history
            WHERE {self.USER_FILTER}
            ORDER BY YEAR(time_stamp) DESC
        """
        return [row[0] for row in self.con.execute(sql_last_date, [self.user_id]).fetchall()]