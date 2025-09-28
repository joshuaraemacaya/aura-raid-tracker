import json
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import TimeoutException


def load_config():
    with open("config.json", "r") as f:
        return json.load(f)


def setup_driver(headless=False):
    options = Options()
    if headless:
        options.add_argument("--headless")
    options.add_argument("--start-maximized")
    return webdriver.Chrome(options=options)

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

def wait_for_login(driver):
    print("Please log in to X manually...")
    WebDriverWait(driver, 300).until(
        EC.presence_of_element_located((By.XPATH, '//a[@href="/home"]'))
    )
    print("Login successful.")


def scroll_to_top(driver):
    container = driver.find_element(By.XPATH, '//div[@data-testid="DmActivityViewport"]')
    flag = True
    while flag == True:
        driver.execute_script("arguments[0].scrollTop = arguments[0].scrollTop - 500;", container)

        time.sleep(2)
        elements = driver.find_elements(By.XPATH, '//span[contains(text(), "Yesterday")]')
        if elements:

            flag == False
            break
        # new_height = driver.execute_script("return document.querySelector('section').scrollTop")
        # if new_height == last_height:
        #     break
        # last_height = new_height


def is_today(timestamp_text):
    today = datetime.now().date()
    try:
        msg_time = datetime.strptime(timestamp_text, "%I:%M %p").date()
        return msg_time == today
    except:
        return True  # fallback: assume true if can't parse


def extract_messages(driver, allowed_users):
    messages = []
    elems = driver.find_elements(By.XPATH, '//div[@data-testid="messageEntry"]')

    for elem in elems:
        try:
            username_elem = elem.find_element(By.XPATH, './/a[contains(@href, "/")]/div/span')
            username = username_elem.text.strip().replace("@", "")

            if username not in allowed_users:
                continue

            text_elem = elem.find_element(By.XPATH, './/div[@dir="auto"]')
            text = text_elem.text.strip()

            
            messages.append({
                "user": username,
                "text": text
            })

        except Exception as e:
            continue  # Skip malformed message entries

    return messages


def save_to_json(data, filename="group_links.json"):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def main():
    config = load_config()
    driver = setup_driver(headless=config.get("headless", False))

    try:
        driver.get("https://x.com/login")
        login_to_x(driver, config["username"], config["password"])

        print("Navigating to group DM...")
        driver.get(config["group_dm_url"])
        time.sleep(5)
        # current progress
        print("Scrolling to load messages...")
        scroll_to_top(driver)

        # print("Extracting link messages...")
        # messages = extract_messages(driver, config["allowed_users"])

        # print(f"Found {len(messages)} link messages.")
        # save_to_json(messages)

    finally:
        driver.quit()


if __name__ == "__main__":
    main()
