FROM python:3.11-slim

RUN useradd -m -u 1000 user
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=user app ./app
COPY --chown=user static ./static

USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    DATABASE_URL=sqlite:////tmp/ledgergate.db

EXPOSE 7860

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]
