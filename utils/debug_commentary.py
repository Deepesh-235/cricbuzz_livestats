import requests

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"

match_id = 41881

url = f"https://cricbuzz-cricket.p.rapidapi.com/mcenter/v1/{match_id}/comm"

headers = {
    "X-RapidAPI-Key": API_KEY,
    "X-RapidAPI-Host": API_HOST
}

r = requests.get(url, headers=headers)

print("Status:", r.status_code)

data = r.json()

print(data.keys())
print("\nSample:")
print(data)