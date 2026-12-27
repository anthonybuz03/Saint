import requests

POSTS_URL = "https://jsonplaceholder.typicode.com/posts"

page = 1
limit = 10
max_pages = 20
all_posts = []

try:
    while True:
        if page > max_pages:
            print("Maximum page limit reached.")
            break

        params = {"_page": page, "_limit": limit}

        print("Requesting page:", page)

        response = requests.get(
            POSTS_URL,
            params=params,
            timeout=10
        )

        if response.status_code == 200:
            posts = response.json()

            if not posts:
                print("No more records.")
                break

            all_posts.extend(posts)

            print("Records retrieved:", len(posts))
            print("Total collected:", len(all_posts))
        
        else:
            print("Unexpected status code:", response.status_code)
            break

        page += 1

    print("Total records collected:", len(all_posts))
    if all_posts:
                    print("First record ID:", all_posts[0].get("id"))
                    print("Last record ID:", all_posts[-1].get("id"))

except requests.RequestException as e:
    print("API error:", e)
print("\n--- COLLECTION SUMMARY ---")
print("Total records collected:", len(all_posts))

if all_posts:
    print("First record ID:", all_posts[0].get("id"))
    print("Last record ID:", all_posts[-1].get("id"))