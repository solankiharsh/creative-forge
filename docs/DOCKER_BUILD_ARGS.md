# Docker Build Arguments for CI/CD

## Required Build Arguments

When building the Docker image in CI/CD pipelines, you **must** pass the following build arguments:

### 1. VITE_BASE_API_URL
- **Description**: The backend API URL
- **Local**: `http://localhost:8080`
- **Dev**: `https://creative-forge-dev.deriv.ai`
- **Prod**: `https://creative-forge.deriv.ai`

### 2. VITE_SUPABASE_URL
- **Description**: Supabase project URL for authentication
- **Format**: `https://[PROJECT-REF].supabase.co`
- **Source**: AWS Secrets Manager (`VITE_SUPABASE_URL`)
- **Required**: YES (for authentication to work)

### 3. VITE_SUPABASE_ANON_KEY
- **Description**: Supabase anonymous/public API key
- **Format**: JWT token (starts with `eyJ...`)
- **Source**: AWS Secrets Manager (`VITE_SUPABASE_ANON_KEY`)
- **Required**: YES (for authentication to work)

---

## CI/CD Pipeline Integration

### For GitHub Actions:

```yaml
- name: Build Docker Image
  run: |
    docker build \
      --build-arg VITE_BASE_API_URL=${{ secrets.VITE_BASE_API_URL }} \
      --build-arg VITE_SUPABASE_URL=${{ secrets.VITE_SUPABASE_URL }} \
      --build-arg VITE_SUPABASE_ANON_KEY=${{ secrets.VITE_SUPABASE_ANON_KEY }} \
      -t creative-forge:latest .
```

### For AWS CodeBuild:

```yaml
phases:
  build:
    commands:
      - docker build 
          --build-arg VITE_BASE_API_URL=${VITE_BASE_API_URL}
          --build-arg VITE_SUPABASE_URL=${VITE_SUPABASE_URL}
          --build-arg VITE_SUPABASE_ANON_KEY=${VITE_SUPABASE_ANON_KEY}
          -t creative-forge:latest .
```

### For Deriv AI Shared Pipeline:

The shared pipeline should be configured to:
1. Fetch `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` from AWS Secrets Manager
2. Pass them as `--build-arg` to the `docker build` command

**Example configuration needed:**
```yaml
build_args:
  - VITE_BASE_API_URL: "https://creative-forge-dev.deriv.ai"
  - VITE_SUPABASE_URL: "from_secrets_manager"
  - VITE_SUPABASE_ANON_KEY: "from_secrets_manager"
```

---

## Why These Are Build Args (Not Runtime Env Vars)

⚠️ **Important**: Vite bakes environment variables into the JavaScript bundle at **build time**, not runtime.

- ❌ **Wrong**: Passing as runtime environment variables in ECS task definition
- ✅ **Correct**: Passing as `--build-arg` during `docker build`

The frontend JavaScript bundle needs these values **before** the Docker image is created.

---

## Verification

After building, you can verify the values are baked in:

```bash
# Check the built static files contain the correct Supabase URL
docker run --rm creative-forge:latest cat /app/static/assets/index-*.js | grep -o 'https://[^"]*\.supabase\.co'

# Should output: https://skrdgouyngibtwxbpsmd.supabase.co
```

If you see `placeholder.supabase.co`, the build args were not passed correctly.

---

## Local Development

For local development, create a `.env` file:

```bash
VITE_BASE_API_URL=http://localhost:8080
VITE_SUPABASE_URL=https://skrdgouyngibtwxbpsmd.supabase.co
VITE_SUPABASE_ANON_KEY=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

Then build with:
```bash
docker-compose build
```

The docker-compose.yaml will automatically use these values.

