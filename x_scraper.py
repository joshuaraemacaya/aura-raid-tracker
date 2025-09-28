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
from collections import Counter


def load_config():
    with open("config.json", "r") as f:
        return json.load(f)


def setup_driver():
    chrome_options = Options()
    chrome_options.add_argument("--log-level=3")
    driver = webdriver.Chrome(options=chrome_options)
    return driver


def login_to_x(driver, username, password):
    driver.get("https://x.com/login")
    wait = WebDriverWait(driver, 20)

    # Wait for username field
    username_input = wait.until(EC.presence_of_element_located((By.NAME, "text")))
    username_input.send_keys(username)
    username_input.send_keys(Keys.RETURN)
    time.sleep(2)

    # Password input (after username)
    password_input = wait.until(EC.presence_of_element_located((By.NAME, "password")))
    password_input.send_keys(password)
    password_input.send_keys(Keys.RETURN)
    time.sleep(5)

def scroll_to_bottom(driver, pause_time=0.5):
    last_height = driver.execute_script("return document.body.scrollHeight")
    scrollHeight = 1500
    config = load_config()
    usernames = set()
    nh = ''
    while True:
        # Scroll down to bottom
        driver.execute_script(f"window.scrollTo(0, {scrollHeight});")

        # Wait to load page
        time.sleep(pause_time)

        # Calculate new scroll height and compare with last height
        new_height = driver.execute_script("return window.scrollY")
        
        if new_height >= last_height:
            last_height = driver.execute_script("return document.body.scrollHeight")
            wait = WebDriverWait(driver, 3)
            try:
                probable_scam = wait.until(EC.presence_of_element_located((By.XPATH, '//span[text()="Show probable spam"]')))
                probable_scam.click()
                time.sleep(1)
                continue

            except TimeoutException:
                continue

        # Get replies
        replies = driver.find_elements(By.XPATH, '//div[@data-testid="User-Name"]/div[2]/div/div/a/div/span')
        for reply in replies:
            username = reply.text.replace('@', '').strip()
            if username in config["users"]:
                usernames.add(reply.text.replace('@', '').strip())

        scrollHeight = scrollHeight + 500
        if nh == new_height:
            break
        nh = new_height
        
    return usernames


def get_likes_and_replies(driver, post_url):
    driver.get(post_url)
    wait = WebDriverWait(driver, 15)
    time.sleep(5)

    # Scroll to load replies
    usernames = scroll_to_bottom(driver)

    return usernames


def save_to_csv(data, filename="x_post_engagement.csv"):
    with open(filename, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(["Post URL", "Username"])
        for url, users in data.items():
            for user in users:
                writer.writerow([url, user])

def save_to_csv_users(data, filename="x_users_engagement.csv"):
    with open(filename, mode='w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(["username", "raid count"])
        for user, value in data.items():
            writer.writerow([user, value])


def main():
    config = load_config()
    driver = setup_driver()
    users = []
    try:
        login_to_x(driver, config["username"], config["password"])

        post_data = {}
        for num, post_url in enumerate(config["post_links"]):
            print(f"Processing link numebr {num+1}: {post_url}")
            usernames = get_likes_and_replies(driver, post_url)
            users.append(usernames)
            post_data[post_url] = usernames
            time.sleep(3)
        save_to_csv(post_data)
        print("Saved engagement data to CSV.")

    finally:
        driver.quit()

    counter = Counter()
    for s in users:
        counter.update(s)
    print(dict(counter))
    save_to_csv_users(dict(counter))



if __name__ == "__main__":
    main()
