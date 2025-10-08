# IAM Permissions Request for Veo3 Access

## Required Roles for Service Account

### Primary Role:
- **Vertex AI User** (`roles/aiplatform.user`)
  - Permission: `aiplatform.endpoints.predict`
  - Permission: `aiplatform.models.predict`

### Optional but Recommended:
- **AI Platform Developer** (`roles/ml.developer`)
  - Additional Vertex AI permissions
  - Model management capabilities

- **Storage Object Viewer** (`roles/storage.objectViewer`)
  - If storing generated videos in Cloud Storage

## Service Account Details:
- **Email**: harsh-pdc-experiments@deriv-ai.iam.gserviceaccount.com
- **Project**: deriv-ai
- **Current Status**: Authentication working, missing predict permissions

## Commands for IAM Team:

### Add Vertex AI User Role:
```bash
gcloud projects add-iam-policy-binding deriv-ai \
    --member="serviceAccount:harsh-pdc-experiments@deriv-ai.iam.gserviceaccount.com" \
    --role="roles/aiplatform.user"
```

### Add AI Platform Developer Role:
```bash
gcloud projects add-iam-policy-binding deriv-ai \
    --member="serviceAccount:harsh-pdc-experiments@deriv-ai.iam.gserviceaccount.com" \
    --role="roles/ml.developer"
```

### Add Storage Object Viewer Role:
```bash
gcloud projects add-iam-policy-binding deriv-ai \
    --member="serviceAccount:harsh-pdc-experiments@deriv-ai.iam.gserviceaccount.com" \
    --role="roles/storage.objectViewer"
```

## Verification Commands:

### Test the permissions:
```bash
# Test if service account can access Vertex AI
gcloud auth activate-service-account harsh-pdc-experiments@deriv-ai.iam.gserviceaccount.com \
    --key-file=/Users/harshsolanki/Downloads/deriv-ai-ac54b485459a.json

# List available models
gcloud ai models list --region=us-central1
```

## Expected Outcome:
After adding these roles, the Veo3 test should return:
- ✅ HTTP 200 (success) instead of HTTP 403 (permission denied)
- Video generation request should be accepted
- May still need Google's approval for Veo3 model access
