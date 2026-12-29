FROM python:3.12-slim
WORKDIR /app
COPY market/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY data data
COPY market market
COPY postgres/schema.sql postgres/schema.sql
CMD ["python","-B","market/server.py"]
