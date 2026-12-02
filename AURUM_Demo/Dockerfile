# Imagen del servidor de AURUM. La conexión cifrada (HTTPS) la pone el proxy (Caddy) delante.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 AURUM_BIND=0.0.0.0
WORKDIR /app
# openssl firma los pases de Apple Wallet.
RUN apt-get update && apt-get install -y --no-install-recommends openssl && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --create-home aurum && mkdir -p /datos && chown aurum /datos
USER aurum
EXPOSE 8770
# /datos guarda la base de datos: debe ser un volumen persistente con copias de seguridad.
CMD ["python3", "servidor.py", "/datos", "8770"]
