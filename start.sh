#!/bin/zsh
# Start the supermarket availability backend without Docker.
# Run: ./start.sh

set -e
cd "$(dirname "$0")"

echo "→ Starting PostgreSQL..."
brew services start postgresql@16 2>/dev/null || true

echo "→ Waiting for PostgreSQL..."
sleep 2

echo "→ Creating DB (if not exists)..."
createdb supermarket_availability 2>/dev/null || true

echo "→ Applying schema..."
psql supermarket_availability -f database/schema.sql 2>/dev/null || true

echo "→ Seeding data..."
psql supermarket_availability -f database/seed.sql 2>/dev/null || true

echo "→ Training ML model (if not trained)..."
if [ ! -f models/availability_model_latest.joblib ]; then
    python3 data/generate_example_dataset.py
    mkdir -p models
    python3 -m ml.train --data data/snapshots.csv --out models/
fi

echo "→ Starting API on http://localhost:8000"
echo "   Swagger UI: http://localhost:8000/docs"
echo ""
export DATABASE_URL="postgresql://localhost/supermarket_availability"
export MODEL_PATH="$(pwd)/models/availability_model_latest.joblib"
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
