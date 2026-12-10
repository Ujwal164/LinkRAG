# One container: FastAPI serves the API and the built React app.
# The image is a read-only public demo with two documents already processed.

FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim
RUN useradd --create-home --uid 1000 app
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=app backend/ ./
COPY --from=web /web/dist /app/frontend/dist
RUN chown app /app/backend
USER app

# Download the embedding model and process the documents now, so the container starts fast.
ENV FASTEMBED_CACHE_PATH=/home/app/models LINKRAG_DEMO=1 PORT=7860
ADD --chown=app https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-63b.pdf samples/NIST.SP.800-63b.pdf
RUN python scripts/make_sample_pdf.py \
 && python scripts/seed_demo.py samples/aquapure-x200-manual.pdf samples/NIST.SP.800-63b.pdf

EXPOSE 7860
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port $PORT"]
