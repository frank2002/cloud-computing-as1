import boto3
from opensearchpy import OpenSearch, RequestsHttpConnection
from opensearchpy.helpers import bulk
import time


OPENSEARCH_HOST = "search-restaurants-7ik6zbmfe5gtfxjcbt7wqg76sq.aos.us-east-1.on.aws"
MASTER_USER = "opensearch"
MASTER_PASSWORD = "xxxxxxxx" # Redacted for Github Public Repo Submission
AWS_REGION = "us-east-1"

DYNAMODB_TABLE_NAME = "yelp-restaurants"


def get_opensearch_client():
    """Initializes and returns an OpenSearch client."""
    client = OpenSearch(
        hosts=[{"host": OPENSEARCH_HOST, "port": 443}],
        http_auth=(MASTER_USER, MASTER_PASSWORD),
        use_ssl=True,
        verify_certs=True,
        connection_class=RequestsHttpConnection,
    )
    return client


def scan_dynamodb_table():
    """Scans the entire DynamoDB table and yields items."""
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    table = dynamodb.Table(DYNAMODB_TABLE_NAME)

    print("Starting scan of DynamoDB table...")
    response = table.scan()
    for item in response.get("Items", []):
        yield item

    while "LastEvaluatedKey" in response:
        print(f"Scanning... Fetched {len(response.get('Items', []))} items.")
        time.sleep(1)
        response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
        for item in response.get("Items", []):
            yield item


if __name__ == "__main__":
    opensearch_client = get_opensearch_client()
    index_name = "restaurants"

    if not opensearch_client.indices.exists(index=index_name):
        opensearch_client.indices.create(index=index_name)
        print(f"Created index '{index_name}'.")

    def generate_actions():
        """Generator function to yield documents for bulk indexing."""
        for item in scan_dynamodb_table():
            document = {
                "RestaurantID": item.get("business_id"),
                "Cuisine": item.get("cuisine"),
            }

            doc_id = item.get("business_id")

            if doc_id:
                yield {"_index": index_name, "_id": doc_id, "_source": document}

    print("Starting to index documents into OpenSearch...")
    success, failed = bulk(opensearch_client, generate_actions())

    print(f"Successfully indexed {success} documents.")
    if failed:
        print(f"Failed to index {len(failed)} documents.")
