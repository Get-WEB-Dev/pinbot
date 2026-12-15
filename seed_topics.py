import json, db
db.upsert("topics", json.load(open("topics.json", encoding="utf-8")))
print("topics loaded")