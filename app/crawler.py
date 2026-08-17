from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import NoSuchElementException

from urllib.parse import urlsplit

website_configs = {
    'bookroom.ir':{
        'cards': '',
        'title': '',
        'author': ''
    },
    'lib.eshia.ir':{
       'cards': '.course',
       'title': '.BookName-sub',
       'author': '.BookAuthor-sub'
    }
}


def crawl_books(url: str) -> list[dict[str, str]]:
    parsed_url = urlsplit(url)
    config = website_configs[parsed_url.netloc]
    
    options = Options()
    # options.add_argument("--headless=new")
    options.binary_location = '/usr/bin/chromium'

    driver = webdriver.Chrome(options=options)

    try:
        driver.get(url)

        cards = WebDriverWait(driver, 15).until(
            EC.presence_of_all_elements_located(
                (By.CSS_SELECTOR, config['cards'])
            )
        )

        books: list[dict[str, str]] = []
        for card in cards:
            try:
                title = card.find_element(By.CSS_SELECTOR, config['title']).text.strip()
                author = card.find_element(By.CSS_SELECTOR, config['author']).text.strip()
            except NoSuchElementException:
                title, author = None, None

            if title and author:
                books.append({"title": title, "author": author})

        return books
    finally:
        driver.quit()