# Step 1: build the React screens
FROM node:22-slim AS screens
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm install
COPY frontend ./
RUN npm run build

# Step 2: run FastAPI, which also serves those screens
FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY data data
COPY --from=screens /app/dist frontend/dist
WORKDIR /app/backend
CMD ["sh", "-c", "uvicorn serve:site --host 0.0.0.0 --port ${PORT:-10000}"]