from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import redis
import os
import time
import json

app = FastAPI()

redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "localhost"),
    port=6379,
    decode_responses=True
)

CACHE_TTL = 30

# -------------------------
# FASE 02 - CACHE
# -------------------------

@app.get("/dados")
def buscar_dados():

    cache_key = "dados_cache"

    cached = redis_client.get(cache_key)

    if cached:
        response = JSONResponse(
            content=json.loads(cached)
        )

        response.headers["X-Cache"] = "HIT"

        return response

    # Simula processamento lento
    time.sleep(2)

    data = {
        "mensagem": "Dados processados",
        "timestamp": time.time()
    }

    redis_client.setex(
        cache_key,
        CACHE_TTL,
        json.dumps(data)
    )

    response = JSONResponse(content=data)

    response.headers["X-Cache"] = "MISS"

    return response


# -------------------------
# FASE 03 - FILA
# -------------------------

@app.post("/pedido/{pedido_id}")
def criar_pedido(pedido_id: int):

    pedido = {
        "pedido_id": pedido_id,
        "status": "novo"
    }

    redis_client.lpush(
        "fila_pedidos",
        json.dumps(pedido)
    )

    return {
        "mensagem": "Pedido enviado para fila",
        "pedido": pedido
    }


# -------------------------
# FASE 04 - RATE LIMIT
# -------------------------

RATE_LIMIT = 5
RATE_WINDOW = 60

@app.middleware("http")
async def rate_limit(request: Request, call_next):

    client_ip = request.client.host

    key = f"rate_limit:{client_ip}"

    requests = redis_client.incr(key)

    if requests == 1:
        redis_client.expire(key, RATE_WINDOW)

    if requests > RATE_LIMIT:
        raise HTTPException(
            status_code=429,
            detail="Rate limit excedido"
        )

    response = await call_next(request)

    response.headers["X-RateLimit-Remaining"] = str(
        RATE_LIMIT - requests
    )

    return response
