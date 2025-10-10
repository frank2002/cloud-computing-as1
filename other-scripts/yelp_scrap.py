import requests
import boto3
import time
import json
from decimal import Decimal

YELP_API_KEY = "xxxxxxxxx" # Redacted for Github Public Repo Submission
YELP_API_HOST = "https://api.yelp.com/v3"
SEARCH_PATH = "/businesses/search"
AWS_REGION = "us-east-1"
DYNAMODB_TABLE_NAME = "yelp-restaurants"

CUISINES = [
    "japanese",
    "italian",
    "mexican",
    "chinese",
    "indian",
    "french",
    "fast food",
]
LOCATION = "Manhattan"
RESTAURANTS_PER_CUISINE = 100
YELP_LIMIT_PER_REQUEST = 50

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
table = dynamodb.Table(DYNAMODB_TABLE_NAME)
seen_business_ids = set()


def search_yelp(cuisine, location, offset):
    url = YELP_API_HOST + SEARCH_PATH
    headers = {"Authorization": f"Bearer {YELP_API_KEY}"}
    params = {
        "term": f"{cuisine} restaurants",
        "location": location,
        "limit": YELP_LIMIT_PER_REQUEST,
        "offset": offset,
    }

    response = requests.get(url, headers=headers, params=params)
    response.raise_for_status()
    return response.json()


def store_in_dynamodb(restaurants, cuisine_type):
    with table.batch_writer() as batch:
        for restaurant in restaurants:
            if restaurant["id"] in seen_business_ids:
                print(f"Duplicate found, skipping: {restaurant['id']}")
                continue

            item_data = {
                "business_id": restaurant["id"],
                "name": restaurant.get("name"),
                "cuisine": cuisine_type,
                "address": ", ".join(
                    restaurant.get("location", {}).get("display_address", [])
                ),
                "coordinates": json.dumps(restaurant.get("coordinates", {})),
                "num_reviews": restaurant.get("review_count"),
                "rating": Decimal(str(restaurant.get("rating", 0))),
                "zip_code": restaurant.get("location", {}).get("zip_code"),
                "insertedAtTimestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            }

            item_data_cleaned = {
                k: v for k, v in item_data.items() if v is not None and v != ""
            }

            batch.put_item(Item=item_data_cleaned)
            seen_business_ids.add(restaurant["id"])

    print(f"Successfully stored {len(restaurants)} restaurants in DynamoDB.")


if __name__ == "__main__":
    total_restaurants_scraped = 0

    for cuisine in CUISINES:
        print(f"\n--- Scraping for cuisine: {cuisine.capitalize()} ---")
        restaurants_for_cuisine = 0

        for offset in range(0, RESTAURANTS_PER_CUISINE, YELP_LIMIT_PER_REQUEST):
            try:
                print(
                    f"Fetching restaurants {offset + 1} to {offset + YELP_LIMIT_PER_REQUEST}..."
                )
                data = search_yelp(cuisine, LOCATION, offset)
                businesses = data.get("businesses", [])

                if not businesses:
                    print("No more results found for this cuisine.")
                    break

                store_in_dynamodb(businesses, cuisine)
                restaurants_for_cuisine += len(businesses)
                total_restaurants_scraped += len(businesses)

                time.sleep(1)

            except Exception as e:
                print(f"An error occurred: {e}")
                break

    print(f"\n--- Scraping Complete ---")
    print(f"Total unique restaurants stored in DynamoDB: {len(seen_business_ids)}")
