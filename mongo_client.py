import os
from pymongo import MongoClient
from motor.motor_asyncio import AsyncIOMotorClient

MONGO_URL = os.getenv("MONGO_URL", "mongodb://mongo:27017")
MONGO_DB = os.getenv("MONGO_DB", "transflow")

# Síncrono (para endpoints que usam PyMongo)
client = MongoClient(MONGO_URL)
db = client[MONGO_DB]

# Assíncrono (para consumer e operações async)
async_client: AsyncIOMotorClient | None = None


async def init_async_client():
    """Inicializa o cliente assíncrono do MongoDB."""
    global async_client
    async_client = AsyncIOMotorClient(MONGO_URL)


async def close_async_client():
    """Fecha o cliente assíncrono do MongoDB."""
    if async_client:
        async_client.close()


def get_corridas_collection():
    """Retorna coleção síncrona (PyMongo)."""
    return db.get_collection("corridas")


def get_corridas_collection_async():
    """Retorna coleção assíncrona (Motor)."""
    if async_client is None:
        raise RuntimeError("Async MongoDB client not initialized. Call init_async_client() first.")
    async_db = async_client[MONGO_DB]
    return async_db.get_collection("corridas")
