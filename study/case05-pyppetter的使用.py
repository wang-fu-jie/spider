import logging
import asyncio
from pyppeteer import launch
from pyppeteer.errors import TimeoutError
from motor.motor_asyncio import AsyncIOMotorClient

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s : %(message)s')
INDEX_URL = 'https://spa2.scrape.center/page/{page}'
TIMEOUT = 10
TOTAL_PAGE = 10
HEADLESS = True
WINDOW_WIDTH = 1366
WINDOW_HEIGHT = 768


MONGO_CONNECTION_STRING = 'mongodb://admin:123456@localhost:27017/'
MONGO_DB_NAME = 'movies'
MONGO_COLLECTION_NAME = 'movies'
client = AsyncIOMotorClient(MONGO_CONNECTION_STRING)
db = client['movies']
collection = db['movies']


browser = None
tab = None


async def init():
    global browser, tab
    browser = await launch(headless=HEADLESS,
                           args=['--disable-infobars',
                           f'--windows-size={WINDOW_WIDTH},{WINDOW_HEIGHT}'])
    tab = await browser.newPage()
    await tab.setViewport({'width': WINDOW_WIDTH, 'height': WINDOW_HEIGHT})



async def scrape_page(url, selector):
    logging.info('scraping %s', url)
    try:
        await tab.goto(url)
        await tab.waitForSelector(selector, options = {
            'timeout': TIMEOUT * 1000,
        } )
    except TimeoutError:
        logging.error('error occurred while scraping %s', url, exc_info=True)


async def scrape_index(page):
    url = INDEX_URL.format(page=page)
    await scrape_page(url, selector='.item .name')


async def parse_index():
    return await tab.querySelectorAllEval('.item .name','nodes => nodes.map(node => node.href)')

async def scrape_detail(url):
    await scrape_page(url, 'h2')


async def parse_detail():
    url = tab.url
    name = await tab.querySelectorEval('h2', 'node => node.innerText')
    categories = await tab.querySelectorAllEval('.categories button span', 'nodes => nodes.map(node => node.innerText)')
    cover = await tab.querySelectorEval('.cover', 'node => node.src')
    score = await tab.querySelectorEval('.score', 'node => node.innerText')
    drama = await tab.querySelectorEval('.drama p', 'node => node.innerText')
    return {
        'url': url,
        'name': name,
        'categories': categories,
        'cover': cover,
        'score': score,
        'drama': drama
    }


async def save_data(data):
    logging.info('saving data %s', data)
    if data:
        return await collection.update_one({
        'name': data.get('name')
    }, {
        '$set': data
    }, upsert=True)
    return None

async def main():
    await init()
    try:
        for page in range(1, TOTAL_PAGE + 1):
            await scrape_index(page)
            detail_urls = await parse_index()
            for detail_url in detail_urls:
                await scrape_detail(detail_url)
                detail_data = await parse_detail()
                logging.info('data %s', detail_data)
                await save_data(detail_data)
    finally:
        await browser.close()




if __name__ == '__main__':
    asyncio.run(main())
