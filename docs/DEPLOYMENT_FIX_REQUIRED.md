# 🚨 DEPLOYMENT FIX REQUIRED

## Issue
The deployed version shows "Failed to fetch" error when trying to login/signup because the Supabase client is connecting to `placeholder.supabase.co` instead of the real Supabase URL.

## Root Cause
The Docker image is being built **without** passing the Supabase credentials as build arguments. Vite needs these at **build time**, not runtime.

---

## ✅ Solution

### Step 1: Update CI/CD Pipeline Configuration

The build pipeline needs to fetch `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` from AWS Secrets Manager and pass them as `--build-arg` to Docker.

**Example Docker Build Command:**
```bash
docker build \
  --build-arg VITE_BASE_API_URL=https://creative-forge-dev.deriv.ai \
  --build-arg VITE_SUPABASE_URL=https://skrdgouyngibtwxbpsmd.supabase.co \
  --build-arg VITE_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9... \
  -t creative-forge:latest .
```

### Step 2: Verify AWS Secrets Manager

Ensure these keys exist in the AWS Secrets Manager secret:
- Secret ARN: `arn:aws:secretsmanager:us-east-1:058264144981:secret:deriv-ai/dev/creative-forge-fH3c5u`
- Required Keys:
  - ✅ `VITE_SUPABASE_URL`
  - ✅ `VITE_SUPABASE_ANON_KEY`

### Step 3: Rebuild and Redeploy

After updating the CI/CD pipeline:
1. Trigger a new build
2. The Docker image will have the correct Supabase URLs baked in
3. Authentication will work in the deployed version

---

## 🔍 How to Verify

### Before Fix (Current State)
```bash
# Check the deployed frontend JavaScript
curl https://creative-forge-dev.deriv.ai | grep -o 'placeholder.supabase.co'
# Output: placeholder.supabase.co ❌
```

### After Fix (Expected State)
```bash
# Should show the real Supabase URL
curl https://creative-forge-dev.deriv.ai | grep -o 'https://[^"]*\.supabase\.co'
# Output: https://skrdgouyngibtwxbpsmd.supabase.co ✅
```

---

## 📋 Checklist for DevOps

- [ ] Confirm Supabase credentials exist in AWS Secrets Manager
- [ ] Update CI/CD pipeline to fetch and pass build args
- [ ] Rebuild Docker image with new build args
- [ ] Redeploy to ECS
- [ ] Verify authentication works on deployed site
- [ ] Check browser console for Supabase connection (no placeholder.supabase.co errors)

---

## 📚 Related Documentation

- **Full Details**: See `docs/DOCKER_BUILD_ARGS.md`
- **Terraform Config**: `deployment/terraform/dev/main.tf` (lines 156-157)
- **Dockerfile**: Lines 18-24 define the build args

---

## ⚠️ Common Mistakes to Avoid

1. ❌ **Adding Supabase vars to ECS environment variables** (runtime)
   - This won't work! Vite needs them at build time.

2. ❌ **Hardcoding credentials in Dockerfile**
   - Security risk! Always use build args.

3. ❌ **Forgetting to fetch from Secrets Manager**
   - The pipeline must fetch these dynamically.

4. ✅ **Correct approach**: 
   - Fetch from Secrets Manager → Pass as `--build-arg` → Docker build → Deploy

---

## 🎯 Success Criteria

After the fix is deployed:
- ✅ Login page loads without errors
- ✅ Users can sign up with email/password
- ✅ Users can log in successfully
- ✅ No "Failed to fetch" or "placeholder.supabase.co" errors in console
- ✅ Authentication persists across page refreshes

