import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("API_KEY")

if not api_key or api_key.strip() == "":
    raise SystemExit("API_KEY is not set in the environment variables.")

url = "https://httpbin.org/headers"
headers = {"X-API-Key": api_key}

try:
    response = requests.get(url, headers=headers, timeout=10)
    print("Status code:", response.status_code)

    if response.status_code == 200:
        returned_headers = response.json().get("headers", {})
        returned_key = returned_headers.get("X-Api-Key")

        if returned_key == api_key:
            print("API key header transmitted successfully.")
        else:
            print("API key header verification failed.")
    else:
        print("Unexpected status code:", response.status_code)
except requests.RequestException as e:
    print(f"Error fetching API headers: {e}")

