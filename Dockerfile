FROM python:3.11-slim

# Render aur Protobuf compatibility ke liye ENV set kiya gaya hai
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION=python

WORKDIR /app

# Pehle sirf requirements copy karo taaki Docker cache fast rahe
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Baaki saara code copy karo
COPY . .

EXPOSE 8080

CMD ["python", "main.py"]