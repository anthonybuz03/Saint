
import requests
import json
import time


def fetch_data(url):

    for attempt in range(1, 4):

        try:
            print("Attempt:", attempt)


            response = requests.get(url, timeout=10)

            return response

        except requests.Timeout:

            print("Request timed out")

            if attempt == 3:
                raise

            delay = 2 ** (attempt - 1)

            print("Retrying in", delay, "seconds")

            time.sleep(delay)



url = "https://jsonplaceholder.typicode.com/posts/15"


try:
    response = fetch_data(url)

    print("Status code:", response.status_code)

    if response.status_code == 200:

        ticket = response.json()
        customer_id = ticket.get("userId")
       
        

        if type(customer_id) is int and customer_id > 0:
            print("Customer ID is valid")
            print("Ticket ID:", ticket.get("id"))
            print("Customer ID:", customer_id)
            print("Ticket title:", ticket.get("title"))
            

            customer_url = f"https://jsonplaceholder.typicode.com/users/{customer_id}"
            print("Customer URL:", customer_url)
           
            customer_response = fetch_data(customer_url)

            print("Customer status code:", customer_response.status_code)


            if customer_response.status_code == 200:

                customer = customer_response.json()


                returned_customer_id = customer.get("id")
                customer_name = customer.get("name")
                customer_email = customer.get("email")


                if returned_customer_id == customer_id:
                    print("Customer ID matches requested ID")
                    print("Returned customer ID:", returned_customer_id)
                    print("Customer name:", customer_name)
                    print("Customer email:", customer_email)


                    combined_data = {
                        "ticket_id": ticket.get("id"),
                        "ticket_title": ticket.get("title"),
                        "customer_id": customer_id,
                        "customer_name": customer_name,
                        "customer_email": customer_email
                    }

                    print("Combined data:", combined_data)


                    json_payload = json.dumps(combined_data, indent=4)

                    print("JSON payload:")
                    print(json_payload)

                else:
                    print("Customer ID mismatch")

            else:

                print("Failed to retrieve customer details")
        else:
            print("Invalid customer ID")

    else:

        print("Failed to retrieve support ticket")

except requests.RequestException as error:
    print("Error occurred while retrieving support ticket:", error)
