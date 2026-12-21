# 1. Import necessary libraries
import requests
import json
import time

def fetch_data(url):
    for attempt in range(1, 4):
        try:
            print("Attempt:", attempt)
            raise requests.Timeout("Simulated timeout")
            response = requests.get(url, timeout=10)
            return response
        except requests.Timeout:
            print("Request timed out")
            if attempt == 3:
                raise
            delay = 2 ** (attempt - 1)
            print("Retrying in", delay, "seconds")
            time.sleep(delay)


try:
    # 4. Define API endpoint
    url = "https://jsonplaceholder.typicode.com/users/3"

    # 5. Call the API and check the status code
    response = fetch_data(url)
    if response.status_code != 200:
        print("Error fetching user data")
        raise RuntimeError("Unexpected status code: " + str(response.status_code))

    # 6. Extract user information
    user_data = response.json()

    # 7. Validate user ID and email
    user_id = user_data.get("id")
    email = user_data.get("email")

    if type(user_id) is not int or user_id <= 0:
        raise ValueError("Invalid user ID")

    if not isinstance(email, str) or not email.strip():
        raise ValueError("Invalid email")

    # 8. Create a combined dictionary
    combined_data = {
        "user_id": user_id,
        "name": user_data.get("name"),
        "username": user_data.get("username"),
        "email": email
    }

    # 9. Convert dictionary into JSON and print
    json_data = json.dumps(combined_data, indent=4)
    print(json_data)

# 10. Handle exceptions
except requests.RequestException as e:
    print("API error:", e)

except ValueError as e:
    print("Validation or data error:", e)

except RuntimeError as e:
    print("Unexpected error:", e)