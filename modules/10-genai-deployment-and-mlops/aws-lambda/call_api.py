"""How a real program uses the deployed model: send measurements, get a species back.

Run:
    export API_URL=https://....lambda-url.ap-southeast-2.on.aws    (from deploy step 8)
    export API_TOKEN=...                                            (from deploy step 0)
    python call_api.py

Works the same against the laptop container: export API_URL=http://127.0.0.1:8080
"""
import os

import requests

# Where the API lives and the password, both read from the environment
api_url = os.environ["API_URL"].rstrip("/")
api_token = os.environ["API_TOKEN"]

# 1. Is it alive?
health_response = requests.get(api_url + "/health", timeout=30)
print("Health:", health_response.json())

# 2. Three penguins measured in the field today
todays_penguins = [
    {"culmen_length_mm": 39.1, "culmen_depth_mm": 18.7, "flipper_length_mm": 181, "body_mass_g": 3750},
    {"culmen_length_mm": 46.5, "culmen_depth_mm": 14.8, "flipper_length_mm": 217, "body_mass_g": 5200},
    {"culmen_length_mm": 49.5, "culmen_depth_mm": 19.0, "flipper_length_mm": 200, "body_mass_g": 3800},
]

# 3. Send them one at a time, the way a phone app would
for penguin in todays_penguins:

    # Send the measurements, with the token in the header
    response = requests.post(
        api_url + "/predict",
        json=penguin,
        headers={"x-token": api_token},
        timeout=30,
    )

    # Read the answer
    answer = response.json()

    # Show what went in and what came out
    print(penguin["culmen_length_mm"], "mm bill ->", answer)
