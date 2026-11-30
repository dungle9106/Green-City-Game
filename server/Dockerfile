# Server bảng xếp hạng Green City. Build từ thư mục gốc của repo:
#   docker build -f server/Dockerfile -t greencity-api .
#   docker run -p 8000:8000 -v greencity-data:/data greencity-api
FROM python:3.12-slim
WORKDIR /app
COPY server/requirements.txt server/requirements.txt
RUN pip install --no-cache-dir -r server/requirements.txt
COPY server server
ENV GREENCITY_DB=/data/greencity.db PORT=8000
RUN mkdir -p /data
EXPOSE 8000
CMD ["sh", "-c", "uvicorn server.app:app --host 0.0.0.0 --port ${PORT}"]
