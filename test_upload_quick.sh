#!/bin/bash
# Quick test to upload an image and verify Supabase Storage

echo "🧪 Quick Supabase Storage Test"
echo "=============================="
echo ""

# Check if server is running
echo "1️⃣ Checking server..."
if curl -s http://localhost:8080/health > /dev/null 2>&1; then
    echo "   ✅ Server is running"
else
    echo "   ❌ Server not running"
    echo "   💡 Start server: cd server && python main.py"
    exit 1
fi
echo ""

# Create a test image
echo "2️⃣ Creating test image..."
cat > /tmp/test_upload.html << 'EOF'
<!DOCTYPE html>
<html>
<body>
<h2>Upload Test Image</h2>
<input type="file" id="fileInput" accept="image/*">
<button onclick="uploadImage()">Upload</button>
<div id="result"></div>

<script>
async function uploadImage() {
    const file = document.getElementById('fileInput').files[0];
    if (!file) {
        alert('Please select a file');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch('http://localhost:8080/api/upload_image', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        document.getElementById('result').innerHTML = 
            '<pre>' + JSON.stringify(result, null, 2) + '</pre>';
        
        // Check if Supabase Storage was used
        if (result.storage_url && result.storage_url.includes('supabase.co')) {
            console.log('✅ Supabase Storage is working!');
            alert('✅ Success! Supabase Storage is working!\n\n' + 
                  'URL: ' + result.storage_url);
        } else {
            console.log('⚠️ Using local storage only');
            alert('⚠️ Local storage only (Supabase Storage not configured)');
        }
    } catch (error) {
        document.getElementById('result').innerHTML = 
            '<p style="color:red;">Error: ' + error + '</p>';
    }
}
</script>
</body>
</html>
EOF

echo "   ✅ Test page created: /tmp/test_upload.html"
echo ""

echo "3️⃣ Testing with curl..."
# Create a small test PNG (1x1 red pixel)
echo -n "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==" | base64 -D > /tmp/test.png

# Upload it
RESPONSE=$(curl -s -X POST http://localhost:8080/api/upload_image \
  -F "file=@/tmp/test.png" 2>&1)

echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"
echo ""

# Check if Supabase Storage URL is present
if echo "$RESPONSE" | grep -q "supabase.co/storage"; then
    echo "✅ SUCCESS! Supabase Storage is working!"
    echo ""
    echo "Storage URL found in response:"
    echo "$RESPONSE" | grep -o 'https://[^"]*supabase.co/storage[^"]*' | head -1
else
    echo "⚠️ Supabase Storage NOT detected"
    echo ""
    echo "Possible reasons:"
    echo "1. Server needs restart (to load new code)"
    echo "2. Supabase credentials not configured"
    echo "3. Supabase bucket 'images' doesn't exist"
    echo ""
    echo "Check server logs for:"
    echo "  - '✅ Supabase Storage Service initialized'"
    echo "  - '✅ Uploaded to Supabase Storage'"
fi
echo ""

# Cleanup
rm -f /tmp/test.png

echo "=============================="
echo "📋 Next Steps:"
echo "1. Restart server if not already: cd server && python main.py"
echo "2. Check server logs for Supabase Storage messages"
echo "3. Upload an image via canvas to test full flow"
echo "4. Or open /tmp/test_upload.html in browser for manual test"
echo ""

