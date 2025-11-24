import os
import json
import asyncio
import logging
from aio_pika import connect_robust, Message

logger = logging.getLogger("transflow.producer")

RABBITMQ_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq:5672/")
EXCHANGE = os.getenv("RABBITMQ_EXCHANGE", "transflow")


async def publish_event(event: dict, routing_key: str = "corrida_finalizada"):
    """Publica um evento no RabbitMQ via aio-pika com retry automático.
    
    Esta função tenta conectar ao RabbitMQ várias vezes com backoff exponencial.
    Se falhar, apenas registra o erro sem lançar exceção (graceful degradation).
    """
    max_attempts = 5
    delay = 1.0
    attempt = 0
    
    while attempt < max_attempts:
        attempt += 1
        try:
            connection = await connect_robust(RABBITMQ_URL, timeout=5)
            async with connection:
                channel = await connection.channel()
                exchange = await channel.declare_exchange(EXCHANGE, durable=True)
                body = json.dumps(event).encode()
                message = Message(body)
                await exchange.publish(message, routing_key=routing_key)
                logger.info(f"Evento publicado: {routing_key} - {event.get('id_corrida')}")
                return
        except Exception as e:
            logger.warning(f"Tentativa {attempt}/{max_attempts} falhou ao publicar: {e}")
            if attempt >= max_attempts:
                logger.error(f"Falha ao publicar evento após {max_attempts} tentativas. "
                           f"Evento será perdido: {event.get('id_corrida')}")
                return  # não relança, apenas registra
            await asyncio.sleep(min(delay, 10.0))
            delay *= 2
