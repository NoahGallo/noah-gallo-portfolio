"""
Page-view counter for the portfolio.

Every page load calls GET /api/GetResumeCounter. The function adds 1 to a
single Cosmos DB document ({"id": "1", "count": N}) and returns the new number.
It counts page loads, not unique people.
"""
import json
import logging
import os

import azure.functions as func
from azure.cosmos import CosmosClient, exceptions

app = func.FunctionApp()

# The counter is one document. Its id is also its partition key.
COUNTER_ID = "1"


def increment_counter(container) -> int:
    """Add 1 to the counter and return the new value.

    The addition happens inside Cosmos DB in one step ("incr"), so two visitors
    arriving at the same moment are both counted.
    """
    add_one = [{"op": "incr", "path": "/count", "value": 1}]

    def patch() -> int:
        item = container.patch_item(
            item=COUNTER_ID, partition_key=COUNTER_ID, patch_operations=add_one
        )
        return item["count"]

    try:
        return patch()
    except exceptions.CosmosResourceNotFoundError:
        logging.warning("Counter document is missing, creating it.")

    try:
        container.create_item({"id": COUNTER_ID, "count": 1})
        return 1
    except exceptions.CosmosResourceExistsError:
        # Another visitor created the document a moment earlier: add to theirs.
        return patch()


def json_response(body: dict, status_code: int) -> func.HttpResponse:
    return func.HttpResponse(
        json.dumps(body),
        status_code=status_code,
        mimetype="application/json",
        # Every page load must reach the function, never a cached answer.
        headers={"Cache-Control": "no-store"},
    )


# No CORS headers: the site and this API share one domain. For local
# development, CORS is set in api/local.settings.json ("Host": {"CORS": "*"}).
@app.function_name(name="GetResumeCounter")
@app.route(route="GetResumeCounter", methods=["GET", "POST"], auth_level=func.AuthLevel.ANONYMOUS)
def get_resume_counter(req: func.HttpRequest) -> func.HttpResponse:
    try:
        client = CosmosClient.from_connection_string(os.environ["AzureResumeConnectionString"])
        container = client.get_database_client("AzureResume").get_container_client("Counter")
        return json_response({"id": COUNTER_ID, "count": increment_counter(container)}, 200)
    except Exception:
        # Full details go to the private log only. Visitors get a generic
        # message and no number.
        logging.exception("Could not update the page-view counter.")
        return json_response({"error": "Counter is temporarily unavailable."}, 500)
