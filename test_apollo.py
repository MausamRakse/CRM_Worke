import os, requests
key = os.getenv("APOLLO_API_KEY", "PFuZ9ijhZOXVf6Hc4XO6ww")
r = requests.post("https://api.apollo.io/v1/mixed_companies/search", headers={"Content-Type": "application/json", "x-api-key": key}, json={"page": 1})
print(r.status_code, r.text)
r2 = requests.post("https://api.apollo.io/v1/organizations/search", headers={"Content-Type": "application/json", "x-api-key": key}, json={"page": 1})
print(r2.status_code, r2.text[:200])
