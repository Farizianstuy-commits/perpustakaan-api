# Image dasar Python versi ringan
FROM python:3.12-slim

# Output log langsung tampil di terminal & tidak membuat berkas .pyc
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Salin requirements lebih dulu agar layer dependensi bisa di-cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Salin kode aplikasi
COPY app ./app

# Jalankan sebagai user biasa (bukan root) demi keamanan
RUN useradd --create-home appuser
USER appuser

EXPOSE 5000

# Cek kesehatan container lewat endpoint /health
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health')" || exit 1

# 1 worker + beberapa thread: data disimpan di memori, sehingga semua
# request harus ditangani proses yang sama agar datanya konsisten.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "app.main:app"]
