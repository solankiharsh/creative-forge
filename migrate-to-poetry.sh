#!/bin/bash

# Creative Forge - Migration to Poetry Script
# This script helps migrate from requirements.txt to Poetry

set -e

echo "🚀 Migrating Creative Forge to Poetry..."

# Check if Poetry is installed
if ! command -v poetry &> /dev/null; then
    echo "❌ Poetry is not installed. Installing Poetry..."
    curl -sSL https://install.python-poetry.org | python3 -
    export PATH="$HOME/.local/bin:$PATH"
fi

echo "✅ Poetry version: $(poetry --version)"

# Navigate to server directory
cd server

# Configure Poetry to use existing virtual environment
echo "🔧 Configuring Poetry..."
poetry config virtualenvs.create false

# Create pyproject.toml if it doesn't exist
if [ ! -f "pyproject.toml" ]; then
    echo "📝 Creating pyproject.toml..."
    cat > pyproject.toml << 'EOF'
[tool.poetry]
name = "creative-forge-server"
version = "1.0.0"
description = "Creative Forge AI Design Agent Backend Server"
authors = ["Harsh Solanki <harsh.solanki@regentmarkets.com>"]
readme = "README.md"

[tool.poetry.dependencies]
python = "^3.12"
fastapi = "^0.104.0"
uvicorn = {extras = ["standard"], version = "^0.24.0"}
anthropic = "^0.7.0"
mcp = "^1.0.0"
toml = "^0.10.0"
openai = "^1.3.0"
ollama = "^0.1.0"
httpx = "^0.25.0"
aiohttp = "^3.9.0"
gunicorn = "^21.2.0"
aiosqlite = "^0.19.0"
requests = "^2.31.0"
Pillow = "^10.1.0"
nanoid = "^2.0.0"
python-multipart = "^0.0.6"
aiofiles = "^23.2.0"
certifi = "^2023.11.0"
websocket-client = "^1.6.0"
rich = "^13.7.0"
typer = "^0.9.0"
langgraph = "0.4.8"
langgraph-checkpoint = "2.0.26"
langgraph-prebuilt = "2.0.2"
langgraph-sdk = "0.1.70"
langgraph-swarm = "0.0.11"
langchain-ollama = "0.3.3"
langchain-openai = "0.3.21"
python-socketio = "5.13.0"
pymediainfo = "^6.1.0"
openai-agents = "^0.1.0"
socksio = "^1.0.0"
piexif = "^1.1.3"

[tool.poetry.group.dev.dependencies]
pyinstaller = "^6.0.0"
pytest = "^7.4.0"
pytest-asyncio = "^0.21.0"
black = "^23.11.0"
isort = "^5.12.0"
flake8 = "^6.1.0"
mypy = "^1.7.0"

[build-system]
requires = ["poetry-core"]
build-backend = "poetry.core.masonry.api"
EOF
fi

# Try to install dependencies
echo "📦 Installing dependencies with Poetry..."
if poetry install; then
    echo "✅ Dependencies installed successfully!"
    
    # Backup old requirements.txt
    if [ -f "requirements.txt" ]; then
        echo "💾 Backing up requirements.txt..."
        mv requirements.txt requirements.txt.backup
        echo "✅ requirements.txt backed up to requirements.txt.backup"
    fi
    
    echo ""
    echo "🎉 Migration completed successfully!"
    echo ""
    echo "Next steps:"
    echo "1. Use 'poetry run python main.py' to run the server"
    echo "2. Use 'poetry add <package>' to add new dependencies"
    echo "3. Use 'poetry update' to update dependencies"
    echo "4. Check the Makefile for common commands"
    
else
    echo "❌ Poetry installation failed. Falling back to pip..."
    
    # Fallback to pip if Poetry fails
    if [ -f "requirements.txt" ]; then
        echo "📦 Installing with pip..."
        pip install -r requirements.txt
        echo "✅ Dependencies installed with pip"
        echo ""
        echo "⚠️  Poetry setup incomplete. You can:"
        echo "1. Continue using pip for now"
        echo "2. Try to fix Poetry configuration manually"
        echo "3. Check Poetry documentation for troubleshooting"
    fi
fi

echo ""
echo "🔍 Checking environment..."
echo "Python: $(python3 --version)"
echo "Poetry: $(poetry --version)"
echo "Current directory: $(pwd)"

echo ""
echo "🏁 Migration script completed!" 