import requests
import json

url = "http://localhost:8000/revision/journaux/update/"
data = {
    "entreprise_id": 191,
    "ecritures": []
}

response = requests.post(url, json=data)
print(f"Status: {response.status_code}")
print(f"Response: {response.text}")
