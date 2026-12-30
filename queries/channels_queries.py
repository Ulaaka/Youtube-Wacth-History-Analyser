import pandas as pd
import numpy as np
from .base_queries import BaseQueries

class ChannelQueries:
    def __init__(self, db, user_id):
        self.base = BaseQueries(db, user_id)

    def the_most_watched_channel_pareto(self, limit = 20, lower_range = None, upper_range = None):
        """
        Finds the most watched channel with the addition of pareto (showing how many percent of total watch do these channels represent)
        :param lower_range: Defines the lower range of dates to consider
        :param upper_range: Defines the upper range of dates to consider
        :return df: Filtered dataframe to the given args with the addition of cumulative percentage
        """

        df = self.base.date_range_handler(lower_range, upper_range, as_dataframe=True)

        df = df.groupby(['channel_name', 'channel_url'], as_index = False).size()\
                .rename(columns = {'channel_name' : 'Channel Name', 'channel_url' : "URL", 'size' : 'Total Watch'})\
                .sort_values('Total Watch', ascending = False)

        df['cum_pct'] = df['Total Watch'].cumsum() / df['Total Watch'].sum() * 100

        df.index = np.arange(1, len(df) + 1)
        return df.reset_index().head(limit)

    def most_watched_channel_alternative(self, limit = 20, lower_range = None, upper_range = None):
        """
        Finds the most watched channel
        :param lower_range: Defines the lower range of dates to consider
        :param upper_range: Defines the upper range of dates to consider
        :return df: Filtered dataframe to the given args
        """

        df = self.base.date_range_handler(lower_range, upper_range, as_dataframe=True)

        df = df.groupby(['channel_name', 'channel_url', 'video_type'], as_index = False).size()\
                .rename(columns = {'channel_name' : 'Channel Name', 'channel_url' : "URL", 'video_type': 'Type', 'size' : 'Total Watch'})\
                .sort_values('Total Watch', ascending = False)

        return self.base.add_index_col(df=df, video_limit=limit)

    def most_watched_channel_per_month(self, lower_range=None, upper_range=None, video_type=None, video_category=None):
        """
        Finds the most watched channel for each month.

        :param lower_range: Lower boundary of date range
        :param upper_range: Upper boundary of date range
        :param video_type: Optional video type filter
        :param video_category: Optional video category filter
        :return df: Filtered dataframe
        """

        time_query, params = self.base.date_range_handler(lower_range, upper_range, as_dataframe=False)

        conditions = []

        if video_type:
            conditions.append("video_type = ?")
            params.append(video_type)

        if video_category:
            conditions.append("video_category = ?")
            params.append(video_category)

        if conditions:
            time_query += " AND " + " AND ".join(conditions)

        sql = f"""
            SELECT month, channel_name, channel_url, total_watched, category
            FROM (
                SELECT *,
                    RANK() OVER (
                        PARTITION BY month
                        ORDER BY total_watched DESC
                    ) AS ranked
                FROM (
                    SELECT
                        strftime(time_stamp, '%Y-%m') AS month,
                        channel_name,
                        channel_url,
                        COUNT(*) AS total_watched,
                        MODE(video_category) AS category
                    FROM watch_history
                    {time_query}
                    GROUP BY
                        strftime(time_stamp, '%Y-%m'),
                        channel_name,
                        channel_url
                ) AS t
            ) AS t1
            WHERE ranked = 1
            ORDER BY month ASC
        """

        df = self.base.con.execute(sql, params).df().rename(columns={
                'month': 'Year - Month', 'channel_name': 'Channel Name',
                'channel_url': 'Channel URL', 'total_watched': 'Total Watch',
                'category': 'Category'
        })

        return self.base.add_index_col(df=df)

    def the_longest_untouched_channel(self, limit = 20, lower_range=None, upper_range=None):
        """
        Needs to have a neglect score where the user can discover channels they used to watch long before
        Calculation: number of days since the last video was watched * the total number videos watched by a channel
        :param video_limit: Defines total number of longest unwatched channels to show
        :param lower_range: If given, defines the lower range of dates to consider
        :param upper_range:  If given, defines the upper range of dates to consider
        :return df: Filtered dataframe to the given args
        """

        time_query , params = self.base.date_range_handler(lower_range, upper_range, as_dataframe=False)
        custom_table = f"""
            SELECT COUNT(*) AS total_count, 
            MAX(time_stamp) AS last_watch,
            channel_name,
            channel_url
            FROM watch_history
            {time_query}
            GROUP BY channel_name, channel_url
        """

        sql = f"""
            SELECT
            channel_name,
            channel_url,
            total_count,
            DATEDIFF('day', last_watch, now()) AS days_since_last,
            DATEDIFF('day', last_watch, now()) * total_count AS neglect_score
            FROM ({custom_table}) AS custom
            ORDER BY neglect_score DESC
        """
        df = self.base.con.execute(sql, params).df()\
            .rename(columns = {'channel_name': 'Channel Name', 'channel_url' : 'URL', 'total_count' : 'Total Watch', 'days_since_last' : 'Since Last Watched', 'neglect_score' : 'Neglect Score'})

        return self.base.add_index_col(df=df, video_limit=limit)

    def number_of_unique_channels_watched_month(self, year_choice=None, month_choice=None):
        """
        Finds the number of unique channels within the given month
        :param year_choice: Year to filter to (defaults to the year of the last recorded day)
        :param month_choice: Month number to filter to (defaults to the month of the last recorded day)
        :return df: Filtered dataframe to the given args
        """
        last_day = self.base.last_day()
        if year_choice is None and last_day:
            year_choice = last_day.year
        if month_choice is None and last_day:
            month_choice = last_day.month

        sql = f"""
            SELECT channel_name, channel_url, COUNT(*) as count
            FROM watch_history
            WHERE {self.USER_FILTER}
            AND YEAR(time_stamp) = ? AND MONTH(time_stamp) = ?
            GROUP BY channel_name, channel_url
            ORDER BY count DESC
        """
        df = self.base.con.execute(sql, [self.user_id, year_choice, month_choice]).df().rename(columns = {'channel_name' : 'Channel Name', 'channel_url' : 'URL', 'count' : 'Total Count'})
        return df

    def channel_trend(self, limit=20, tolerance = 60, year=None, video_type=None, video_category=None):
        """
        Finds channel trend over the selected year (split into months) or the whole time (years)

        tolerance defines in the top given channels, how many times does the channel have to appear to show it as highlighted.
        Basically, what number should justify that channel to be highlighted.

        :param limit: Defines the number of top channels to show (Top 10, 20 etc)
        :param year: If given, the result is in months, else, in distinct number of years found.
        :param video_type: if given, filters the dataframe to video type (reel, video, unavailable)
        :param video_category: if given, filters the dataframe to video category (Music, Blogs etc)
        :return df, channels_top :  Filtered dataframe and a list of channels to be highlighted
        """

        df = self.base.history_table.copy()
        df = df.assign(Year=df['time_stamp'].dt.year, Month=pd.Categorical(df['time_stamp'].dt.month_name(), categories=self.base.month_order, ordered=True))

        df = df[df['Year'] == year] if year else df
        df = df[df["video_type"] == video_type] if video_type else df
        df = df[df["video_category"] == video_category] if video_category else df

        month_or_year = "Month" if year else "Year"

        df = df.groupby([month_or_year, "channel_name", "channel_url"], as_index=False, observed=True).size()
        df["Rank"] = df.groupby(month_or_year, observed=True)["size"].rank(method="first", ascending=False).astype(int)
        df = df.rename(columns={"channel_name": "Channel Name", "channel_url": "Channel URL", "size": "Count"})

        df = df[df["Rank"] <= limit]

        threshold = df[month_or_year].nunique() * tolerance // 100
        periods_in_top = df.groupby("Channel Name", observed=True)[month_or_year].nunique()
        channels_top = periods_in_top[periods_in_top >= threshold].index.tolist()

        df = df.sort_values([month_or_year, "Rank"]).reset_index(drop=True)
        return df, channels_top


    def channel_network(self):
        """
        Finds pairs of channels often watched one after the other
        :return dict: {((name_a, url_a), (name_b, url_b)): count}
        """
        MIN_EDGE = 2
        cols = ["channel_name", "channel_url"]
        next_cols = ["next_name", "next_url"]

        df = self.base.create_session_groups(self.base.history_table.copy())

        df[next_cols] = df.groupby("group")[cols].shift(-1)

        df = df.dropna(subset=cols + next_cols)

        df = df[(df["channel_name"] != df["next_name"]) | (df["channel_url"] != df["next_url"])]

        counts = df.value_counts(cols + next_cols)
        counts = counts[counts > MIN_EDGE]

        return {
            ((name_a, url_a), (name_b, url_b)): int(count)
            for (name_a, url_a, name_b, url_b), count in counts.items()
        }