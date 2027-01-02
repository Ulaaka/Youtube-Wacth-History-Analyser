import dateutil.parser, concurrent.futures, asyncio, os, re
import numpy as np

from bs4 import BeautifulSoup
from main.requests import Requests
from queries.base_queries import BaseQueries
from concurrent.futures import ThreadPoolExecutor
category_mapping = {
    '1': 'Film & Animation', 
    '2': 'Autos & Vehicles',
    '10': 'Music',
    '15': 'Pets & Animals',
    '17': 'Sports',
    '18': 'Short Movies',
    '19': 'Travel & Events',
    '20': 'Gaming',
    '21': 'Videoblogging',
    '22': 'People & Blogs',
    '23': 'Comedy',
    '24': 'Entertainment',
    '25': 'News & Politics',
    '26': 'Howto & Style', 
    '27': 'Education', 
    '28': 'Science & Technology',
    '30': 'Movies', 
    '31': 'Anime/Animation', 
    '32': 'Action/Adventure', 
    '33': 'Classics', 
    '34': 'Comedy', 
    '35': 'Documentary', 
    '36': 'Drama', 
    '37': 'Family', 
    '38': 'Foreign', 
    '39': 'Horror', 
    '40': 'Sci-Fi/Fantasy', 
    '41': 'Thriller', 
    '42': 'Shorts', 
    '43': 'Shows', 
    '44': 'Trailers'
}

region_codes_list = [
    'AE', 'BH', 'DZ', 'EG', 'IQ', 'JO', 'KW', 
    'LB', 'LY', 'MA', 'OM', 'QA', 'SA', 'TN', 
    'YE', 'AZ', 'BY', 'BG', 'BD', 'BA', 'CZ', 
    'DK', 'AT', 'CH', 'DE', 'GR', 'AU', 'BE', 
    'CA', 'GB', 'GH', 'IE', 'IL', 'IN', 'JM', 
    'KE', 'MT', 'NG', 'NZ', 'SG', 'UG', 'US', 
    'ZA', 'ZW', 'AR', 'BO', 'CL', 'CO', 'CR', 
    'DO', 'EC', 'ES', 'GT', 'HN', 'MX', 'NI', 
    'PA', 'PE', 'PR', 'PY', 'SV', 'UY', 'VE', 
    'EE', 'FI', 'PH', 'FR', 'SN', 'HR', 'HU', 
    'AM', 'ID', 'IS', 'IT', 'JP', 'GE', 'KZ', 
    'KR', 'LU', 'LA', 'LT', 'LV', 'MK', 'MY', 
    'NO', 'NP', 'NL', 'PL', 'BR', 'PT', 'MD', 
    'RO', 'RU', 'LK', 'SK', 'SI', 'ME', 'RS', 
    'SE', 'TZ', 'TH', 'TR', 'UA', 'PK', 'VN', 
    'HK', 'TW', 'CY', 'KH', 'LI', 'PG']

class HTML_Parser:

    def __init__(self, html_text, db, user_id):
        self.soup = BeautifulSoup(html_text, "lxml")
        self.user_id = user_id
        self.stored_videos = BaseQueries(db, user_id).stored_videos

    def html_parser(self):
        request = Requests()
        history_list = []
        matches = list(self.soup.find_all("div", class_="outer-cell mdl-cell mdl-cell--12-col mdl-shadow--2dp"))
        SECTION_SIZE = 40

        sections = [matches[i:i+SECTION_SIZE] for i in range(0, len(matches), SECTION_SIZE)]

        with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
            for result in list(executor.map(lambda section: self.section_parsing(section, request), sections)):
                history_list.extend((self.user_id , *row) for row in result)

        return history_list

    def section_parsing(self, section, request):
        rows = self.extract_info(section)

        new_ids = list({v[0][-11:] for v in rows if v[0] not in self.stored_videos})
        found = asyncio.run(request.find_duration_video(new_ids)) if new_ids else {}

        for video in rows:
            link = video[0]
            video_id = link[-11:]

            if link in self.stored_videos:
                details = self.stored_videos[link]

            elif video_id in found:
                seconds = found[video_id][0]
                category = found[video_id][1]
                details = [self.define_type(seconds), self.category_mapper(category), np.round(seconds / 60 * 2) / 2]
            else:
                details = ["unavailable", "unavailable", -1]
            video[2:2] = details

        return tuple(rows)

    def extract_info(self, section_list):
        return_list = []
        for i in section_list:

            if i.find(string=lambda t: t and t.strip().startswith("Details:")):
                continue

            sub_content = i.find("div", "content-cell mdl-cell mdl-cell--6-col mdl-typography--body-1")

            # find the links (should be 2)
            matches = sub_content.find_all("a")

            if (len(matches)) < 2:
                continue

            # find the link, and title for both video and channel
            video_link = matches[0].get("href")
            video_name = matches[0].get_text(strip=True)
            channel_link = matches[1].get("href")
            channel_name = matches[1].get_text(strip=True)

            # the timestamp
            timestamp = list(sub_content.stripped_strings)[-1].replace("\u202f", " ")
            timestamp = dateutil.parser.parse(timestamp).strftime("%Y-%m-%d %H:%M:%S")

            if not self.video_authenticator(video_link):
                continue

            return_list.append([video_link, video_name, channel_link, channel_name, timestamp])
        return return_list

    def video_authenticator(self, url):
        match = re.search(r"(?:https?://)?(?:www\.)?youtube\.com/([^/?#]+)", url)
        if match:
            if match.group(1) == "watch":
                return True

        return False

    def define_type(self, seconds):
        if seconds <= 180:
            return "reel"
        elif seconds == -1:
            return "unavailable video"
        else:
            return "video"

    def category_mapper(self, categoryID):
        """
        Maps the category id of video to its descriptiosn

        input: category ID
        param: mapped description
        """
        try:
            return category_mapping[categoryID]
        except:
            return "could not be identified"


    def html_chunker(self, size = 1000000):
        """
        Slice large html file into smaller chunks for testing
        """
        chunk = str(self.soup)[: size]
        with open(os.path.join("data_folder", "watch-history.html"), "w", encoding="utf-8") as f:
            f.write(chunk)
