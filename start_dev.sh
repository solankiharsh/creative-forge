#!/bin/bash

# Add Poetry to PATH
export PATH="/Users/harshsolanki/.local/bin:$PATH"

# Check if Poetry is available
if ! command -v poetry &> /dev/null; then
    echo "❌ Poetry not found. Please install Poetry first."
    echo "Run: curl -sSL https://install.python-poetry.org | python3 -"
    exit 1
fi

echo "✅ Poetry found: $(poetry --version)"

# Start the development server
echo "🚀 Starting Creative Forge development server..."
make dev
