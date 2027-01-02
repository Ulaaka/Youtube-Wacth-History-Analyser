from queries.base_queries import BaseQueries

class HTML_Processor:
    def __init__(self, history_list, videos_list, db, user_id):
        self.query = BaseQueries(db, user_id)
        self.query.insert_history(history_list)
        self.query.insert_videos(videos_list)