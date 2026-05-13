import redis
import os
import json
import time

redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=6379,
    decode_responses=True
)

print("Worker iniciado...")

while True:

    _, pedido_json = redis_client.brpop("fila_pedidos")

    pedido = json.loads(pedido_json)

    print(f"Processando pedido: {pedido}")

    time.sleep(3)

    print(f"Pedido concluído: {pedido['pedido_id']}")
