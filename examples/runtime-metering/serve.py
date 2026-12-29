# Prisma 0.15 handles spawning its engine via Prisma.connect().
import litellm.proxy.db.prisma_engine as engine
import uvicorn

engine.initialize_query_engine = lambda client: None
uvicorn.run("litellm.proxy.proxy_server:app", host="127.0.0.1", port=55440)
