import json
import time
import csv
import concurrent.futures
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
from collections import Counter
from threading import Lock

csv_lock = Lock()  # to prevent concurrent write corruption

def load_config():
    with open("config.json", "r") as f:
        return json.load(f)


def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--disable-background-networking")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--enable-unsafe-swiftshader")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--log-level=3")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-logging"])
    return webdriver.Chrome(options=chrome_options)


def load_cookies(driver):
    driver.get("https://x.com")
    with open("cookies.json", "r", encoding="utf-8") as f:
        cookies = json.load(f)
    for cookie in cookies:
        cookie.pop("sameSite", None)
        try:
            driver.add_cookie(cookie)
        except Exception:
            continue
    driver.refresh()
    time.sleep(2)


def scroll_to_bottom(driver, config, pause_time=0.3, max_scrolls=50):
    usernames = set()
    last_height = 0
    for _ in range(max_scrolls):
        driver.execute_script("window.scrollBy(0, 1500);")
        time.sleep(pause_time)

        replies = driver.find_elements(By.XPATH, '//div[@data-testid="User-Name"]/div[2]/div/div/a/div/span')
        for reply in replies:
            username = reply.text.replace('@', '').strip()
            if username in config["users"]:
                usernames.add(username)

        new_height = driver.execute_script("return window.scrollY")
        if new_height == last_height:
            break
        last_height = new_height
    return usernames


def process_post(post_url, config):
    try:
        driver = setup_driver()
        load_cookies(driver)
        driver.get(post_url)
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "body"))
        )
        time.sleep(2)

        usernames = scroll_to_bottom(driver, config)
        driver.quit()
        print(f"✅ Completed: {post_url} ({len(usernames)} users found)")
        return usernames
    except WebDriverException as e:
        print(f"⚠️ Error on {post_url}: {e}")
        return set()


def save_to_csv_users(data, filename="x_users_engagement.csv"):
    with csv_lock:
        with open(filename, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(["username", "raid count"])
            for user, value in data.items():
                writer.writerow([user, value])


def main():
    config = load_config()
    post_links = config["post_links"]

    # Parallel execution using ThreadPoolExecutor (I/O heavy)
    results = []
    print(f"🚀 Running {len(post_links)} URLs in parallel...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
        futures = [executor.submit(process_post, url, config) for url in post_links]
        for future in concurrent.futures.as_completed(futures):
            results.append(future.result())

    # Aggregate results
    counter = Counter()
    for usernames in results:
        counter.update(usernames)

    print(f"✅ Total unique users found: {len(counter)}")
    save_to_csv_users(dict(counter))
    print("💾 Saved to x_users_engagement.csv")


if __name__ == "__main__":
    main()
