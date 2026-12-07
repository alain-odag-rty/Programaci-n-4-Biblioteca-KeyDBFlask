
import os
import redis
from dotenv import load_dotenv

load_dotenv()

HOST = os.getenv("KEYDB_HOST", "localhost")
PUERTO = int(os.getenv("KEYDB_PORT", 6379))
CONTRASENA = os.getenv("KEYDB_PASSWORD") or None

cliente = redis.Redis(
    host=HOST,
    port=PUERTO,
    password=CONTRASENA,
    decode_responses=True
)
