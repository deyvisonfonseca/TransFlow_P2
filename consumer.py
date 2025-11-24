import os
import json
import asyncio
import logging
from aio_pika import connect_robust, IncomingMessage
from .database.redis_client import add_balance_atomic
from .database.mongo_client import get_corridas_collection_async

logger = logging.getLogger("transflow.consumer")

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")
EXCHANGE = os.getenv("RABBITMQ_EXCHANGE", "transflow")
QUEUE = os.getenv("RABBITMQ_QUEUE", "corrida_queue")


async def _upsert_corrida(coll, payload):
    """Upsert de corrida no MongoDB com status processado."""
    id_corrida = payload.get("id_corrida")
    payload["status"] = "processed"
    if id_corrida:
        return await coll.update_one(
            {"id_corrida": id_corrida},
            {"$set": payload},
            upsert=True
        )
    else:
        return await coll.insert_one(payload)


async def handle_message(message: IncomingMessage):
    """Processa evento de corrida finalizada: atualiza Redis e Mongo."""
    async with message.process():
        try:
            payload = json.loads(message.body.decode())
            motorista = payload.get("motorista", {}).get("nome")
            valor = float(payload.get("valor_corrida", 0))
            
            # Atualizar saldo do motorista no Redis (atomicamente)
            if motorista:
                await add_balance_atomic(motorista, valor)
                logger.info(f"Saldo atualizado para {motorista}: +{valor}")
            
            # Atualizar/inserir corrida no MongoDB
            coll = get_corridas_collection_async()
            await _upsert_corrida(coll, payload)
            logger.info(f"Corrida processada: {payload.get('id_corrida')}")
        except Exception as e:
            logger.exception(f"Erro ao processar corrida: {e}")


async def start_consumer():
    """Inicia o consumer com retry/backoff.

    Se o RabbitMQ ainda não estiver pronto no momento do start, tenta novamente
    com backoff exponencial até `max_attempts` vezes.
    """
    max_attempts = 8
    delay = 1.0
    attempt = 0
    logger.info("Iniciando consumer RabbitMQ (com retry)...")
    while attempt < max_attempts:
        attempt += 1
        try:
            connection = await connect_robust(RABBITMQ_URL)
            async with connection:
                channel = await connection.channel()
                exchange = await channel.declare_exchange(EXCHANGE, durable=True)
                queue = await channel.declare_queue(QUEUE, durable=True)
                await queue.bind(exchange, routing_key="corrida_finalizada")
                await queue.consume(handle_message, no_ack=False)
                logger.info("Consumer iniciado com sucesso!")
                # keep running
                while True:
                    await asyncio.sleep(1)
        except Exception as e:
            logger.warning(f"Tentativa {attempt}/{max_attempts} falhou ao iniciar consumer: {e}")
            if attempt >= max_attempts:
                logger.exception("Falha ao iniciar consumer após várias tentativas. Abortando.")
                raise
            # aguardar com backoff exponencial, mas limite o delay
            await asyncio.sleep(min(delay, 30.0))
            delay *= 2
