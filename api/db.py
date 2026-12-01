import os
import threading
from pymongo import MongoClient, ASCENDING
from pymongo.errors import PyMongoError

_client = None
_lock = threading.Lock()

def get_db():
    global _client
    uri = os.getenv("MONGO_URL", "").strip()
    if not uri:
        raise RuntimeError("MONGO_URL is not configured")
    if _client is None:
        with _lock:
            if _client is None:
                _client = MongoClient(
                    uri,
                    serverSelectionTimeoutMS=4000,
                    connectTimeoutMS=4000,
                    socketTimeoutMS=5000,
                    retryWrites=True,
                )
    name = os.getenv("MONGO_DB_NAME", "aadi_userbot").strip() or "aadi_userbot"
    db = _client[name]
    db.users.create_index([("user_id", ASCENDING)], unique=True)
    db.welcome_settings.create_index([("chat_id", ASCENDING)], unique=True)
    db.shayari.create_index([("user_id", ASCENDING)])
    return db

def save_user(user, chat_id=None):
    user_id = user.get("id")
    if not user_id:
        return
    get_db().users.update_one(
        {"user_id": int(user_id)},
        {"$set": {
            "first_name": str(user.get("first_name", ""))[:128],
            "username": str(user.get("username", ""))[:64],
            "last_seen_chat": int(chat_id) if chat_id is not None else None,
        }, "$setOnInsert": {"user_id": int(user_id)}},
        upsert=True,
    )

def set_welcome(chat_id, text, updated_by):
    get_db().welcome_settings.update_one(
        {"chat_id": int(chat_id)},
        {"$set": {"text": text[:3000], "updated_by": int(updated_by)}},
        upsert=True,
    )

def get_welcome(chat_id):
    item = get_db().welcome_settings.find_one({"chat_id": int(chat_id)}, {"_id": 0, "text": 1})
    return item.get("text") if item else None

def delete_welcome(chat_id):
    get_db().welcome_settings.delete_one({"chat_id": int(chat_id)})

def add_shayari(user_id, text):
    get_db().shayari.insert_one({"user_id": int(user_id), "text": text[:1500]})

def random_shayari(user_id):
    items = list(get_db().shayari.aggregate([
        {"$match": {"user_id": int(user_id)}},
        {"$sample": {"size": 1}},
        {"$project": {"_id": 0, "text": 1}},
    ]))
    return items[0]["text"] if items else None

def ping_database():
    get_db().command("ping")
    return True
