import requests
import time
import datetime

# ==== CONFIG ====
BEARER_TOKEN = "AAAAAAAAAAAAAAAAAAAAAErs3wEAAAAAH%2FKaYZrbt%2FQ4%2FRsdhvIP1t9P%2BRA%3D0A5OtVJSGF7WvYF05DFoq2Pu80cr6RMqRj5g4TpwPOdtiQ10IK"
TWEET_ID = "1975096434342121856"  # Replace with the target tweet ID

# ==== FUNCTIONS ====

def create_headers(token):
    return {"Authorization": f"Bearer {token}"}

def get_tweet_info(tweet_id, headers):
    """Fetch the original tweet info to get conversation_id and author_id (retry if rate-limited)."""
    url = f"https://api.x.com/2/tweets/{tweet_id}?tweet.fields=conversation_id,author_id"

    while True:
        response = requests.get(url, headers=headers)
        if response.status_code == 429:  # Rate limit hit
            reset_time = response.headers.get("x-rate-limit-reset")
            wait_for = max(int(reset_time) - int(time.time()), 60) if reset_time else 60
            print(f"⚠️ Rate limit reached. Waiting {wait_for} seconds...")
            time.sleep(wait_for)
            continue

        response.raise_for_status()
        return response.json()["data"]

def get_reply_usernames(conversation_id, author_id, headers):
    """Collect usernames from all replies in the conversation."""
    url = "https://api.x.com/2/tweets/search/recent"
    query = f"conversation_id:{conversation_id} -from:{author_id}"  # Exclude original author
    params = {
        "query": query,
        "max_results": "100",
        "tweet.fields": "author_id,conversation_id,created_at",
        "expansions": "author_id",
        "user.fields": "username",
    }

    usernames = set()
    next_token = None

    while True:
        if next_token:
            params["next_token"] = next_token

        response = requests.get(url, headers=headers, params=params)

        if response.status_code == 429:
            reset_time = response.headers.get("x-rate-limit-reset")
            wait_for = max(int(reset_time) - int(time.time()), 60) if reset_time else 60
            print(f"⏳ Rate limit reached while fetching replies. Waiting {wait_for} seconds...")
            time.sleep(wait_for)
            continue

        response.raise_for_status()
        data = response.json()

        users = data.get("includes", {}).get("users", [])
        for u in users:
            usernames.add(u["username"])

        print(f"Fetched {len(usernames)} unique users so far...")

        next_token = data.get("meta", {}).get("next_token")
        if not next_token:
            break

        time.sleep(1.5)  # Avoid spamming API too fast

    return sorted(usernames)

# ==== MAIN ====
if __name__ == "__main__":
    headers = create_headers(BEARER_TOKEN)

    # Step 1: Get conversation_id and author_id
    tweet = get_tweet_info(TWEET_ID, headers)
    conversation_id = tweet["conversation_id"]
    author_id = tweet["author_id"]

    print(f"Tweet {TWEET_ID} belongs to conversation {conversation_id}")
    print("Fetching all usernames who replied...\n")

    # Step 2: Fetch usernames
    usernames = get_reply_usernames(conversation_id, author_id, headers)

    print(f"\n✅ Done! Found {len(usernames)} unique users who replied.")
    for u in usernames:
        print(f"@{u}")

    # Step 3: Save to file
    with open("reply_usernames.txt", "w", encoding="utf-8") as f:
        f.write("\n".join([f"@{u}" for u in usernames]))

    print("\nSaved to reply_usernames.txt ✅")
