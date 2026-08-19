from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import NoSuchElementException

from urllib.parse import urlsplit

import os
import json
import requests
from bs4 import BeautifulSoup

website_configs = {
    'bookroom.ir':{
        'cards': 'div.flex.flex-col.justify-between.w-full',
        'title': '.text-xl.text-custom-text-1.mb-1',
        'author': "a[href*='author-']",
        'publisher': "a[href*='publications-']",

    },
    'lib.eshia.ir':{
       'cards': '.course',
       'title': '.BookName-sub',
       'author': '.BookAuthor-sub',
       'publisher': '---',
    }
}


def crawl_books(url: str) -> list[dict[str, str]]:
    parsed_url = urlsplit(url)
    netloc = parsed_url.netloc

    
    options = Options()
    # options.add_argument("--headless=new")
    options.binary_location = '/usr/bin/chromium'

    driver = webdriver.Chrome(options=options)

    try:
        driver.get(url)

        if netloc in website_configs:
            return crawl_known_site(netloc, driver)
        else:
            return crawl_unknown_site(netloc, driver)

    finally:
        driver.quit()



def crawl_known_site(netloc:str, driver: webdriver):
    config = website_configs[netloc]
    cards = WebDriverWait(driver, 15).until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, config['cards'])
        )
    )
    books: list[dict[str, str]] = []

    for card in cards:
        onebook = {'title':'', 'author':'', 'publisher':''}
        for k in onebook:
            try:
                onebook[k] = card.find_element(By.CSS_SELECTOR, config[k]).text
                onebook[k] = onebook[k].strip() if onebook[k] is not None else 'UNKNOWN'
            except NoSuchElementException:
                onebook[k] = 'UNKNOWN' 

        if onebook['title'] != 'UNKNOWN':
            books.append({"title": onebook['title'], "author": onebook['author'], "publisher": onebook['publisher']})

    return books



def crawl_unknown_site(url: str, driver: webdriver):
    html = driver.page_source
    books = extract_books_from_html(html)
    
    return books

def clean_html(raw_html: str) -> str:
    soup = BeautifulSoup(raw_html, "html.parser")

    for tag in soup(["script", "style", "nav", "footer", "header", "svg", "noscript"]):
        tag.decompose()

    content = soup.body if soup.body else soup
    
    # Alternatively, you can use `content.get_text(separator="\n", strip=True)`
    return content.prettify()  # Truncate to a safe token limit if needed


def extract_books_from_html(html_content: str) -> list[dict]:
    # api_key = os.getenv("OPENROUTER_API_KEY")
    # if not api_key:
    #     raise ValueError("OPENROUTER_API_KEY environment variable is not set.")

    cleaned_content = clean_html(html_content)


    system_prompt = (
        """
        You are an expert data extractor. Extract all book titles and their respective authors and publishers
        from the provided HTML/webpage snippet.\n
        Return ONLY a valid JSON array of objects with the following keys:\n
        '- "title": string (Book title)\n'
        '- "author": string (Author name, or "Unknown" if not specified)\n'
        '- "publisher": string (Publisher name, or "Unknown" if not specified)\n\n
        Do not include markdown code block formatting (e.g., ```json), just return raw JSON.\n
        """
    )

    user_prompt = f"HTML Content:\n{cleaned_content}"

    response = requests.post(
        url="http://192.168.0.110:11435/api/generate",
        headers={
            "Content-Type": "application/json",
        },
        json={
            "model": "gemma3",
            "prompt": system_prompt + user_prompt,
            "options":{"temperature": 0.2},
            "stream": False
        }
    )

    if response.status_code != 200:
        print(f"Error {response.status_code}: {response.text}")
        return []

    result = response.json()
    raw_reply = result["response"].strip()

    # Clean markdown fences if the model included them despite instructions
    if raw_reply.startswith("```"):
        raw_reply = raw_reply.split("\n", 1)[-1]
        raw_reply = raw_reply.rsplit("```", 1)[0].strip()
    try:
        data = json.loads(raw_reply)
    # Handle cases where model wraps output under a top-level key like {"books": [...]}
        if isinstance(data, dict):
            for key in ["books", "results", "data", "items"]:
                if key in data and isinstance(data[key], list):
                    return data[key]
        return data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        print("Failed to parse JSON output from model:")
        print(raw_reply)
        return []
