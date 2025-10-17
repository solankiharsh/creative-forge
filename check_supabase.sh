#!/bin/bash
# Quick Supabase Storage Diagnostic

echo ""
echo "🔍 Supabase Storage Diagnostic"
echo "=============================="
echo ""

# Check 1: Environment variables
echo "1️⃣ Checking environment variables..."
if grep -q "VITE_SUPABASE_URL" .env 2>/dev/null; then
    SUPABASE_URL=$(grep "VITE_SUPABASE_URL" .env | cut -d'=' -f2)
    echo "   ✅ VITE_SUPABASE_URL: $SUPABASE_URL"
else
    echo "   ❌ VITE_SUPABASE_URL not found in .env"
fi

if grep -q "VITE_SUPABASE_ANON_KEY" .env 2>/dev/null; then
    ANON_KEY=$(grep "VITE_SUPABASE_ANON_KEY" .env | cut -d'=' -f2 | cut -c1-20)
    echo "   ✅ VITE_SUPABASE_ANON_KEY: ${ANON_KEY}..."
else
    echo "   ❌ VITE_SUPABASE_ANON_KEY not found in .env"
fi
echo ""

# Check 2: Server running
echo "2️⃣ Checking server status..."
if curl -s http://localhost:8080/health > /dev/null 2>&1; then
    echo "   ✅ Server is running on http://localhost:8080"
else
    echo "   ❌ Server not responding"
    echo "   💡 Start with: cd server && python main.py"
fi
echo ""

# Check 3: Storage service file exists
echo "3️⃣ Checking storage service files..."
if [ -f "server/services/storage_service.py" ]; then
    echo "   ✅ storage_service.py exists"
else
    echo "   ❌ storage_service.py not found"
fi

if [ -f "server/services/utils/message_utils.py" ]; then
    echo "   ✅ message_utils.py exists"
else
    echo "   ❌ message_utils.py not found"
fi
echo ""

# Check 4: Local files directory
echo "4️⃣ Checking local storage..."
if [ -d "server/user_data/files" ]; then
    FILE_COUNT=$(ls -1 server/user_data/files | wc -l | tr -d ' ')
    echo "   ✅ Local storage exists: $FILE_COUNT files"
else
    echo "   ❌ Local storage directory not found"
fi
echo ""

# Check 5: Recent server logs
echo "5️⃣ Checking recent server logs..."
if [ -f "server.log" ]; then
    if grep -q "Supabase Storage" server.log 2>/dev/null; then
        echo "   ✅ Supabase Storage logs found"
        echo ""
        echo "   Recent Supabase activity:"
        grep "Supabase Storage\|storage_service" server.log | tail -3 | sed 's/^/      /'
    else
        echo "   ⚠️  No Supabase Storage activity in logs"
        echo "   💡 Server may be running old code - restart needed"
    fi
else
    echo "   ⚠️  No server.log file found"
fi
echo ""

# Check 6: Test Supabase connectivity
echo "6️⃣ Testing Supabase connectivity..."
if [ -n "$SUPABASE_URL" ]; then
    if curl -s -o /dev/null -w "%{http_code}" "$SUPABASE_URL" | grep -q "200\|404"; then
        echo "   ✅ Can reach Supabase"
    else
        echo "   ❌ Cannot reach Supabase"
    fi
else
    echo "   ⚠️  Skipped (no URL configured)"
fi
echo ""

echo "=============================="
echo "📋 Summary"
echo "=============================="
echo ""
echo "Next steps:"
echo "1. If server not running: cd server && python main.py"
echo "2. Check TESTING_GUIDE.md for detailed testing"
echo "3. Upload an image via canvas to test"
echo ""

