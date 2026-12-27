import requests
import time

url = "https://httpbin.org/status/200"
max_attempts = 3

try:
    for attempt in range(1, max_attempts + 1):
        print("Attempt:", attempt)

        try:

            response = requests.get(url, timeout=10)

        except requests.Timeout:
            print("Request timed out.")

            if attempt == max_attempts:
                print("Maximum attempts reached.")
                break

            delay = 2 ** (attempt - 1)
            print("Retrying in", delay, "seconds...")
            time.sleep(delay)
            continue

        print("Status code:", response.status_code)

        if response.status_code == 200:
            print("Request successful.")
            break

        elif response.status_code == 429:
            print("Rate limit exceeded.")
            if attempt == max_attempts:
                print("Maximum attempts reached.")
                break

            retry_after = response.headers.get("Retry-After", "3")
            print("Retry after:", retry_after)
            print("Original data type:", type(retry_after))

            try:
                wait_seconds = int(retry_after)

                if wait_seconds < 0:
                    raise ValueError("Negative waiting time")

            except ValueError:
                print("Invalid Retry-After value. Using fallback.")
                wait_seconds = 3
            print("Converted data type:", type(wait_seconds))

            print("Waiting for", wait_seconds, "seconds...")
            time.sleep(wait_seconds)
            print("Waiting completed.")

        elif response.status_code in [500, 502, 503, 504]:
            print("Temporary server error.")

            if attempt == max_attempts:
                print("Maximum attempts reached.")
                break

            wait_seconds = 2 ** (attempt - 1)

            print("Retrying in", wait_seconds, "seconds...")
            time.sleep(wait_seconds)

        else:
            print("Unexpected status code:", response.status_code)
            break

except requests.RequestException as e:
    print("API error:", e)