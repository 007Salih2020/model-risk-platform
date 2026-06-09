#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# start.sh — One-click launcher for Model Risk Platform
# Starts FastAPI backend + Streamlit UI
# Usage: ./start.sh
# ─────────────────────────────────────────────────────────────────────────────

set -e

echo ""
echo "🏦  Model Risk Platform — Starting..."
echo "────────────────────────────────────────"

# ── 1. Clean Python cache ─────────────────────────────────────────────────────
echo "🧹  Cleaning Python __pycache__ and .pyc files..."
find . -type d -name "__pycache__" -not -path "./.git/*" -not -path "./venv/*" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -not -path "./.git/*" -not -path "./venv/*" -delete 2>/dev/null || true
echo "    ✓ Python cache cleared"

# ── 2. Clean Streamlit cache ──────────────────────────────────────────────────
echo "🧹  Cleaning Streamlit cache..."
rm -rf ~/.streamlit/cache 2>/dev/null || true
rm -rf .streamlit/cache 2>/dev/null || true
rm -rf /tmp/streamlit_* 2>/dev/null || true
echo "    ✓ Streamlit cache cleared"

# ── 3. Pin to venv — bypass Anaconda/system Python entirely ──────────────────
echo "🐍  Setting up virtual environment..."
VENV_DIR="$(pwd)/venv"

if [ ! -f "$VENV_DIR/bin/python" ]; then
    echo "    ⚠️  No venv found — creating one..."
    python3 -m venv "$VENV_DIR"
    echo "    ✓ venv created"
fi

# Use absolute paths — never rely on PATH or conda activation
PYTHON="$VENV_DIR/bin/python"
PIP="$VENV_DIR/bin/pip"
UVICORN="$VENV_DIR/bin/uvicorn"
STREAMLIT="$VENV_DIR/bin/streamlit"

echo "    ✓ Using: $PYTHON"

API_PORT="${API_PORT:-8090}"
UI_PORT="${UI_PORT:-8506}"
API_BASE="http://localhost:${API_PORT}"
UI_BASE="http://localhost:${UI_PORT}"

# ── 4. Install deps if needed ─────────────────────────────────────────────────
if ! $PYTHON -c "import fastapi" &>/dev/null; then
    echo "📦  Installing dependencies..."
    $PIP install -r requirements.txt --quiet
fi
echo "    ✓ Dependencies ready"

# ── 5. Check .env ─────────────────────────────────────────────────────────────
if [ ! -f ".env" ]; then
    echo "⚠️   No .env file found. Creating a local SQLite config..."
    cat > .env <<'EOF'
DATABASE_URL=sqlite:///./mrp_local.db
APP_ENV=development
SECRET_KEY=change-this-secret
LOG_LEVEL=INFO
UPLOAD_DIR=./uploads
MAX_UPLOAD_SIZE_MB=50
DEFAULT_ADMIN_USER=admin
DEFAULT_ADMIN_PASSWORD=change-in-production
EOF
    echo "    ✓ .env created — edit it to configure optional Azure services"
fi

# ── 6. Create uploads dir ─────────────────────────────────────────────────────
mkdir -p uploads exports

# ── 6b. Kill anything already on our ports ────────────────────────────────────
echo "🔌  Clearing ports $API_PORT and $UI_PORT..."
lsof -ti :"$API_PORT" | xargs kill -9 2>/dev/null || true
lsof -ti :"$UI_PORT" | xargs kill -9 2>/dev/null || true
sleep 1
echo "    ✓ Ports cleared"

# ── 7. Start FastAPI backend in background ────────────────────────────────────
echo ""
echo "🚀  Starting FastAPI backend on $API_BASE ..."
$UVICORN src.main:app --host localhost --port "$API_PORT" --reload &
FASTAPI_PID=$!
echo "    ✓ FastAPI PID: $FASTAPI_PID"

# Wait for FastAPI to be ready
echo "    ⏳ Waiting for API to be ready..."
for i in {1..15}; do
    if curl -s "$API_BASE/health" > /dev/null 2>&1; then
        echo "    ✓ API is up"
        break
    fi
    sleep 1
done

# ── 8. Launch Streamlit (foreground) ─────────────────────────────────────────
echo ""
echo "🌐  Starting Streamlit UI on $UI_BASE ..."
echo "────────────────────────────────────────"
echo "    API docs:  $API_BASE/docs"
echo "    UI:        $UI_BASE"
echo "────────────────────────────────────────"
echo "    Press Ctrl+C to stop both services"
echo ""

# Trap Ctrl+C to kill FastAPI too
trap "echo ''; echo '🛑  Stopping...'; kill $FASTAPI_PID 2>/dev/null; exit 0" INT TERM

MRP_API_BASE="$API_BASE" $STREAMLIT run ui.py \
    --server.port "$UI_PORT" \
    --server.address localhost \
    --server.headless false \
    --browser.gatherUsageStats false

# If streamlit exits, kill FastAPI too
kill $FASTAPI_PID 2>/dev/null || true
