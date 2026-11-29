from redis import Redis

from app.core.config import get_settings

# A conexão é aberta sob demanda; criar o cliente não acessa o servidor.
redis_client = Redis.from_url(
    get_settings().redis_url,
    socket_connect_timeout=3,
    socket_timeout=3,
)
