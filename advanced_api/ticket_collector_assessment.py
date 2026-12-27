import requests
import time

TICKETS_URL = "https://jsonplaceholder.typicode.com/posts"

limit = 20
max_pages = 10
max_attempts = 3

all_tickets = []
collection_complete = False

page = 1

try:
    while page <= max_pages:
        tickets = []
        page_success = False

        print(f"\nRequesting page: {page}")

        for attempt in range(1, max_attempts + 1):
            print("Attempt:", attempt)

            try:
                response = requests.get(
                TICKETS_URL,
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

                if response.status_code != 200:
                    print("Unexpected status code:", response.status_code)
                    break

                response.raise_for_status()
                tickets = response.json()
                page_success = True

                if not tickets:
                    collection_complete = True

                break

            except requests.Timeout:
                print("Request timed out.")

                if attempt == max_attempts:
                    print("Maximum attempts reached.")
                    break

                wait_seconds = 2 ** (attempt - 1)
                print(f"Retrying in {wait_seconds} seconds...")
                time.sleep(wait_seconds)

            except requests.RequestException as error:
                print("Request failed:", error)
                break

        if not page_success:
            break

        all_tickets.extend(tickets)

        if collection_complete:
            break

        page += 1

except Exception as error:
    print("Unexpected error:", error)

print("\n--- COLLECTION SUMMARY ---")
print("Total records collected:", len(all_tickets))

if collection_complete:
    print("Collection completed successfully.")
else:
    print("Warning: Collection may be incomplete.")

if all_tickets:
    print("First ticket ID:", all_tickets[0].get("id"))
    print("Last ticket ID:", all_tickets[-1].get("id"))