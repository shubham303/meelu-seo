FROM python:3.12-slim
RUN pip install --no-cache-dir aiohttp==3.11.18
WORKDIR /app
COPY server.py .
ENV PYTHONUNBUFFERED=1
EXPOSE 8099
CMD ["python", "server.py"]
