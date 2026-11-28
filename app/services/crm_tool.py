
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

CRM_BASE_URL = "http://127.0.0.1:8001"

# Configure automatic retries
retry_strategy = Retry(
    total=2,
    backoff_factor=0.5,
    status_forcelist=[500, 502, 503, 504],
    allowed_methods=["GET"]
)

adapter = HTTPAdapter(max_retries=retry_strategy)

session = requests.Session()
session.mount("http://", adapter)


def get_customer_details(customer_id: int) -> dict:
    """
    Fetch customer details from the Mock CRM API.
    """

    try:
        response = session.get(
            f"{CRM_BASE_URL}/customers/{customer_id}",
            timeout=5
        )

        if response.status_code == 404:
            return {
                "success": False,
                "error": f"Customer {customer_id} not found."
            }

        response.raise_for_status()

        return {
            "success": True,
            "customer": response.json()
        }

    except requests.exceptions.Timeout:
        return {
            "success": False,
            "error": "CRM request timed out. Please try again later."
        }

    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "error": "CRM service is unavailable."
        }

    except requests.exceptions.RequestException as error:
        return {
            "success": False,
            "error": f"CRM request failed: {str(error)}"
        }
