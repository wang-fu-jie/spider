import requests
import logging
import re
import pymongo
import multiprocessing
from pyquery import PyQuery as pq
from urllib.parse import urljoin

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s : %(message)s')

BASE_URL = 'https://ssr1.scrape.center/'
TOTAL_PAGE = 10

MONGO_CONNECTION_STRING = 'mongodb://admin:123456@localhost:27017/'
MONGO_DB_NAME = 'movies'
MONGO_COLLECTIONS_NAME = 'movies'
client = pymongo.MongoClient(MONGO_CONNECTION_STRING)
db = client[MONGO_DB_NAME]
collection = db[MONGO_COLLECTIONS_NAME]


def scrape_page(url):
    logging.info('scraping %s...', url)
    try:
        response = requests.get(url)
        if response.status_code == 200:
            return response.text
        logging.error('get invalid code %s while scraping %s', response.status_code, url)
        return None
    except requests.RequestException:
        logging.error('error occurred while scraping %s', url, exc_info=True)
        return None


def scrape_index(page):
    index_url = f'{BASE_URL}/page/{page}'
    return scrape_page(index_url)


def parse_index_page(html):
    doc = pq(html)
    links = doc('.el-row .name')
    for link in links.items():
        href = link.attr('href')
        detail_url = urljoin(BASE_URL, href)
        logging.info('get detail url %s', detail_url)
        yield detail_url


def scrape_detail(url):
    return scrape_page(url)


def parse_detail(html):
    doc = pq(html)
    cover = doc('img.cover').attr('src')
    name = doc('a>h2').text()
    categories = [item.text() for item in doc('.categories button span').items()]
    publish_at = doc('.info:contains(上映)').text()
    publish_at = re.search(r'(\d{4}-\d{2}-\d{2})', publish_at).group(1) \
        if re.search(r'(\d{4}-\d{2}-\d{2})', publish_at) else None
    drama = doc('.drama p').text()
    score = doc('p.score').text()
    score = float(score) if score else None
    return {
        'cover': cover,
        'name': name,
        'categories': categories,
        'publish_at': publish_at,
        'drama': drama,
        'score': score
    }


def save_data(data):
    collection.update_one(
        {'name': data.get('name')},
        {'$set': data},
        upsert=True)


def main(page):
    index_html = scrape_index(page)
    detail_urls = parse_index_page(index_html)
    for detail_url in detail_urls:
        detail_html = scrape_detail(detail_url)
        data = parse_detail(detail_html)
        logging.info('get detail data %s', data)
        logging.info('save data to mongodb')
        save_data(data)
        logging.info('data saved successfully')


if __name__ == '__main__':
    pool = multiprocessing.Pool()
    pages = range(1, TOTAL_PAGE + 1)
    pool.map(main, pages)
    pool.close()
    pool.join()
