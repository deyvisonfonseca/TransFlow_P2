import os
import uuid
import asyncio
import logging
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from dotenv import load_dotenv

load_dotenv()

from .models.corrida_model import CorridaIn, CorridaDB
from .database.mongo_client import get_corridas_collection, init_async_client, close_async_client
from .database.redis_client import get_balance
from .producer import publish_event
from .consumer import start_consumer

logger = logging.getLogger("transflow.app")


async def _insert_corrida(coll, doc):
    return await asyncio.to_thread(coll.insert_one, doc)


async def _find_corridas(coll, filter_):
    docs = await asyncio.to_thread(lambda: list(coll.find(filter_)))
    for d in docs:
        d.pop("_id", None)
    return docs


app = FastAPI(title="TransFlow")


@app.on_event("startup")
async def startup_event():
    """Inicializa Mongo assíncrono e consumer RabbitMQ."""
    logger.info("Iniciando aplicação TransFlow...")
    
    # Inicializar MongoDB assíncrono
    await init_async_client()
    logger.info("MongoDB assíncrono inicializado.")
    
    # Iniciar consumer (aio-pika com retry/backoff)
    logger.info("Iniciando consumer RabbitMQ...")
    asyncio.create_task(start_consumer())
    logger.info("Consumer iniciado em background!")


@app.on_event("shutdown")
async def shutdown_event():
    """Encerra conexões ao desligar."""
    logger.info("Encerrando aplicação...")
    await close_async_client()
    logger.info("Aplicação encerrada.")


@app.post("/corridas")
async def criar_corrida(corrida: CorridaIn):
    try:
        id_corrida = uuid.uuid4().hex[:8]
        doc = CorridaDB(id_corrida=id_corrida, **corrida.dict()).dict()
        
        # Salvar documento inicial no MongoDB
        coll = get_corridas_collection()
        await _insert_corrida(coll, doc)
        logger.info(f"Corrida criada no Mongo: {id_corrida}")
        
        # Publicar evento para processamento assíncrono (em background)
        event = doc.copy()
        event.pop("_id", None)  # Remove MongoDB ObjectId que não é JSON serializable
        asyncio.create_task(publish_event(event))
        logger.info(f"Evento agendado para publicação: {id_corrida}")
        
        return JSONResponse(status_code=202, content={"id_corrida": id_corrida, "status": "pending"})
    except Exception as e:
        logger.exception(f"Erro ao criar corrida: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/corridas")
async def listar_corridas():
    try:
        coll = get_corridas_collection()
        return await _find_corridas(coll, {})
    except Exception as e:
        logger.exception(f"Erro ao listar corridas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/corridas/{forma_pagamento}")
async def filtrar_corridas(forma_pagamento: str):
    try:
        coll = get_corridas_collection()
        return await _find_corridas(coll, {"forma_pagamento": forma_pagamento})
    except Exception as e:
        logger.exception(f"Erro ao filtrar corridas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/saldo/{motorista}")
async def obter_saldo(motorista: str):
    try:
        saldo = await get_balance(motorista)
        return {"motorista": motorista, "saldo": saldo}
    except Exception as e:
        logger.exception(f"Erro ao obter saldo: {e}")
        raise HTTPException(status_code=500, detail=str(e))
