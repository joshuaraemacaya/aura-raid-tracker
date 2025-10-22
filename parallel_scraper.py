import json
import time
import csv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter


def load_config():
    with open("config.json", "r") as f:
        return json.load(f)


def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_argument("--headless=new")  # remove this line if you want visible browser
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    driver = webdriver.Chrome(options=chrome_options)
    return driver


def add_cookies(driver):
    driver.get("https://x.com")
    time.sleep(3)
    with open("cookies.json", "r", encoding="utf-8") as f:
        cookies = json.load(f)
    for cookie in cookies:
        cookie.pop("sameSite", None)
        try:
            driver.add_cookie(cookie)
        except Exception:
            pass
    driver.refresh()
    time.sleep(3)


def scroll_to_bottom(driver, config, pause_time=0.5):
    last_height = driver.execute_script("return document.body.scrollHeight")
    scrollHeight = 1500
    usernames = set()
    nh = ''
    while True:
        driver.execute_script(f"window.scrollTo(0, {scrollHeight});")
        time.sleep(pause_time)
        new_height = driver.execute_script("return window.scrollY")

        if new_height >= last_height:
            last_height = driver.execute_script("return document.body.scrollHeight")
            probable_spam = driver.find_elements(By.XPATH, '//span[text()="Show probable spam"]')
            if probable_spam:
                probable_spam[0].click()
                time.sleep(1)
                continue
            else:
                break

        replies = driver.find_elements(By.XPATH, '//div[@data-testid="User-Name"]/div[2]/div/div/a/div/span')
        for reply in replies:
            username = reply.text.replace('@', '').strip()
            if username in config["users"]:
                usernames.add(username)

        scrollHeight += 500
        if nh == new_height:
            break
        nh = new_height

    return usernames


def process_post(post_url):
    config = load_config()
    driver = setup_driver()
    add_cookies(driver)
    print(f"Started: {post_url}")

    try:
        driver.get(post_url)
        time.sleep(5)
        usernames = scroll_to_bottom(driver, config)
        print(f"Finished: {post_url} ({len(usernames)} users)")
        return usernames
    except Exception as e:
        print(f"Error on {post_url}: {e}")
        return set()
    finally:
        driver.quit()


def save_to_csv_users(counter_data, filename="x_users_engagement.csv"):
    with open(filename, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(["username", "raid_count"])
        for user, count in counter_data.items():
            writer.writerow([user, count])


def main():
    config = load_config()
    post_links = config["post_links"]

    all_users = []

    # Run multiple Selenium sessions in parallel
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(process_post, url): url for url in post_links}

        for future in as_completed(futures):
            url = futures[future]
            usernames = future.result()
            all_users.extend(usernames)

    # Aggregate and count all users across posts
    counter = Counter(all_users)
    save_to_csv_users(counter)

    print(f"\n✅ Saved aggregated user engagement to x_users_engagement.csv")
    print(f"Total unique users: {len(counter)}")


if __name__ == "__main__":
    main()
