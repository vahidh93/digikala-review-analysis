from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from elasticsearch import Elasticsearch
import time
import json

# the function with a specified number of reviews to scrape
def scrape_to_elasticsearch(max_reviews=200):
    # connecting to elasticsearch.
    es = Elasticsearch(
        "https://localhost:9200", # *the point is to use https instead of http
        http_auth=("elastic", ""), 
        verify_certs=False 
    )

    # selenium configuation
    options = Options()
    options.add_argument("--disable-gpu")
    service = Service(executable_path="chromedriver.exe")
    driver = webdriver.Chrome(service=service, options=options)

    # creating a list to save the data
    docs = []

    try:
        driver.get("https://www.digikala.com/product/dkp-11801878/%D9%87%D8%AF%D9%81%D9%88%D9%86-%D8%A8%D9%84%D9%88%D8%AA%D9%88%D8%AB%DB%8C-%D8%A7%D9%86%DA%A9%D8%B1-%D9%85%D8%AF%D9%84-soundcore-r50i-a3949/")
        driver.maximize_window()
        wait = WebDriverWait(driver, 20)

        # clicking on load button
        button_selector = "div.border-complete-t-200.py-3 > button"
        while True:
            try:
                button = driver.find_element(By.CSS_SELECTOR, button_selector)
                if button.is_displayed():
                    break
            except Exception:
                driver.execute_script("window.scrollBy(0, 300);")
                time.sleep(0.4)

        button.click()
        time.sleep(2)

        # specifying the article number
        article_number = 1

        while article_number <= max_reviews:  # Stop after max_reviews
            page_source = driver.page_source
            soup = BeautifulSoup(page_source, "html.parser")
            
            # extracting the articles
            articles = soup.find_all(
                "article", 
                class_=lambda x: x and x.startswith("py-3 lg:mt-0 br-list-vertical-no-padding-200")
            )

            for article in articles:
                if article_number > max_reviews:  # Break the loop if max_reviews is reached
                    break

                paragraphs = article.find_all(
                    "p", 
                    class_=lambda x: x and x.startswith("text-body-1 text")
                )
                article_text = "\n".join(p.get_text(strip=True) for p in paragraphs)

                # saving the data to a dictionary with "article_number" and "content" keys
                document = {
                    "article_number": article_number,
                    "content": article_text,
                }

                response = es.index(index="digikala_reviews", id=str(article_number), body=document)
                print(f"Indexed document: {response}")
                print(f"Saved to Elasticsearch: {response['_id']}")
                
                # appending to save to JSON file
                docs.append(document)
                
                article_number += 1

            # going to the next page
            try:
                next_button = driver.find_element(
                    By.XPATH, 
                    "//div[contains(@class, 'text-primary-700 cursor-pointer') and contains(., 'بعدی')]"
                )
                if next_button.is_displayed():
                    next_button.click()
                    time.sleep(7) # setting the time to 7 for more waiting time due to the connectivity issues and the site dynamic
                else:
                    break
            except Exception:
                break

    finally:
        driver.quit()

    # saving to JSON file
    with open('digikala_reviews.json', 'w', encoding='utf-8') as json_file:
        json.dump(docs, json_file, ensure_ascii=False, indent=4)

if __name__ == "__main__":
    scrape_to_elasticsearch(max_reviews=200)  # Set the max number of reviews
    print("Data scraped and saved to Elasticsearch and JSON file.")
