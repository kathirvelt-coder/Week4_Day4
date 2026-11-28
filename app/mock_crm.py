
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Mock CRM API")

customers = {
    1: {
        "id": 1,
        "name": "Arun",
        "plan": "Basic",
        "email": "arun@example.com",
        "city": "Chennai"
    },
    2: {
        "id": 2,
        "name": "Priya",
        "plan": "Premium",
        "email": "priya@example.com",
        "city": "Bangalore"
    },
    3: {
        "id": 3,
        "name": "Rahul",
        "plan": "Standard",
        "email": "rahul@example.com",
        "city": "Hyderabad"
    },
    4: {
        "id": 4,
        "name": "Karthik",
        "plan": "Basic",
        "email": "karthik@example.com",
        "city": "Coimbatore"
    },
    5: {
        "id": 5,
        "name": "Divya",
        "plan": "Premium",
        "email": "divya@example.com",
        "city": "Mumbai"
    }
}


@app.get("/customers/{customer_id}")
def get_customer(customer_id: int):
    customer = customers.get(customer_id)

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    return customer
