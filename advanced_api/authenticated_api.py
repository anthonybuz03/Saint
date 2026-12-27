import requests
import os
from dotenv import load_dotenv

load_dotenv()
api_token = os.getenv("API_TOKEN")

if not api_token or api_token.strip() == "":
    raise SystemExit("API_TOKEN is not set in the environment variables.")


url = "https://httpbin.org/bearer"
headers = {
    "Authorization": f"Bearer {api_token}"
}

try:
    response = requests.get(
        url,
        headers=headers,
        timeout=10
    )



    if response.status_code == 200:
        print("Authenticated:", response.json().get("authenticated"))
        print("Authentication successful")
    elif response.status_code == 401:
        print("Unauthorized: Invalid or missing token.")
    elif response.status_code == 403:
        print("Forbidden: You do not have permission to access this resource.")
    else:
        print("Unexpected status code:", response.status_code)


except requests.RequestException as error:
    print("API error:", error)