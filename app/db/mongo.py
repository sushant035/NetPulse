from pymongo import MongoClient

from app.config import MONGODB_DB_NAME, MONGODB_URI

client = MongoClient(MONGODB_URI)


def get_client():
    return client


def get_db():
    return client[MONGODB_DB_NAME]


def close_mongo_client():
    client.close()
