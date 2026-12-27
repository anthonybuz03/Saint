

import requests
import time

USERS_URL = "https://jsonplaceholder.typicode.com/users"

limit = 3
max_pages = 10
max_attempts = 3

all_users = []
collection_complete = False

page = 1

while page <= max_pages:
    users = []
    page_success = False

    print(f"\nRequesting page: {page}")

    for attempt in range(1, max_attempts + 1):

        print("Attempt:", attempt)

        try:
            response = requests.get(
                USERS_URL,
                params={"_page": page, "_limit": limit},
                timeout=5
            )

            print("Status code:", response.status_code)

            if response.status_code == 429:
                print("Rate limit reached.")

                if attempt == max_attempts:
                    print("Maximum attempts reached.")
                    break

                retry_after = response.headers.get("Retry-After")

                try:
                    wait_seconds = int(retry_after) if retry_after else 3

                    if wait_seconds < 0:
                        raise ValueError("Negative waiting time")

                except ValueError:
                    wait_seconds = 3

                print(f"Retrying in {wait_seconds} seconds...")
                time.sleep(wait_seconds)
                continue

            if response.status_code in [500, 502, 503, 504]:
                print("Temporary server error.")

                if attempt == max_attempts:
                    print("Maximum attempts reached.")
                    break

                delay = 2 ** (attempt - 1)

                print(f"Retrying in {delay} seconds...")
                time.sleep(delay)
                continue

            response.raise_for_status()

            users = response.json()

            if not isinstance(users, list):
                raise ValueError("Expected a list of users")

            for user in users:

                if not isinstance(user, dict):
                    raise ValueError("Invalid user record")

                user_id = user.get("id")
                email = user.get("email")

                if type(user_id) is not int or user_id <= 0:
                    raise ValueError("Invalid user ID")

                if not isinstance(email, str) or not email.strip():
                    raise ValueError("Invalid email")

            all_users.extend(users)
            page_success = True

            print("Records retrieved:", len(users))
            print("Total collected:", len(all_users))

            break

        except requests.Timeout:
            print("Request timed out.")

            if attempt == max_attempts:
                print("Maximum attempts reached.")
                break

            delay = 2 ** (attempt - 1)

            print(f"Retrying in {delay} seconds...")
            time.sleep(delay)
            continue

        except ValueError as e:
            print("Validation error:", e)
            break

        except requests.RequestException as e:
            print("API error:", e)
            break

    if not page_success:
        print("Page retrieval failed.")
        break

    if not users:
        collection_complete = True
        print("No more records.")
        break

    
    if len(users) < limit:
        collection_complete = True
        print("Final page reached.")
        break

    page += 1

print("\n--- COLLECTION SUMMARY ---")

print("Total records collected:", len(all_users))

if collection_complete:
    print("Collection completed successfully.")
else:
    print("Warning: Collection may be incomplete.")

if all_users:
    print("First user ID:", all_users[0].get("id"))
    print("Last user ID:", all_users[-1].get("id"))

