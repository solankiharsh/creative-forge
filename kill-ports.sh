#!/bin/bash

# Creative Forge - Kill Ports Script
# Kills all processes running on backend and frontend ports

BACKEND_PORT=57988
FRONTEND_PORT=5174

echo "🔪 Creative Forge - Killing Port Processes"
echo "=========================================="

# Function to kill processes on a port
kill_port() {
    local port=$1
    local service_name=$2
    
    echo "🔍 Checking port $port ($service_name)..."
    
    # Find PIDs using the port
    local pids=$(lsof -ti :$port 2>/dev/null)
    
    if [ -z "$pids" ]; then
        echo "✅ Port $port is already free"
        return 0
    fi
    
    echo "🎯 Found processes on port $port: $pids"
    
    # Kill the processes
    for pid in $pids; do
        echo "💀 Killing PID $pid..."
        kill -9 $pid 2>/dev/null
        if [ $? -eq 0 ]; then
            echo "✅ Successfully killed PID $pid"
        else
            echo "⚠️  Failed to kill PID $pid (may already be dead)"
        fi
    done
    
    # Verify port is free
    sleep 1
    local remaining=$(lsof -ti :$port 2>/dev/null)
    if [ -z "$remaining" ]; then
        echo "✅ Port $port is now free"
    else
        echo "❌ Port $port still has processes: $remaining"
        return 1
    fi
}

# Kill backend port
kill_port $BACKEND_PORT "Backend"

# Kill frontend port  
kill_port $FRONTEND_PORT "Frontend"

# Clean up any leftover files
echo ""
echo "🧹 Cleaning up temporary files..."
rm -f /tmp/creative-forge-backend.pid
rm -f /tmp/creative-forge-backend.log

echo ""
echo "🎉 All ports cleared! You can now run 'make dev' safely"
echo ""
echo "Quick commands:"
echo "  make dev     - Start both servers"
echo "  make stop    - Stop background servers"
echo "  ./kill-ports.sh - Kill all port processes (this script)"
