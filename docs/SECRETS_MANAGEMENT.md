# 🔐 Secrets Management Guide

## Overview

This document explains how secrets are managed in the Creative Forge project and how to prevent accidentally committing sensitive information.

---

## 🚨 Critical Rules

### **NEVER commit these:**
- ❌ `.env` files
- ❌ API keys or passwords
- ❌ Database connection strings with credentials
- ❌ Supabase URLs or keys
- ❌ OAuth client secrets
- ❌ Service account credentials

### **ALWAYS use:**
- ✅ Environment variables (`.env` files - gitignored)
- ✅ AWS Secrets Manager (for production)
- ✅ Placeholder values in documentation
- ✅ `env.template` for structure (no real values)

---

## 📁 File Structure

### **Local Development:**
```
.env                          # ← Real secrets (GITIGNORED)
env.template                  # ← Template with placeholders (COMMITTED)
react/.env                    # ← Frontend secrets (GITIGNORED)
```

### **Production (AWS ECS):**
```
AWS Secrets Manager           # ← All production secrets
Terraform                     # ← References secrets, doesn't contain them
```

---

## 🛡️ Protection Mechanisms

### **1. .gitignore**
All `.env` files are ignored:
```
.env
.env.local
.env.*.local
*.env
*.env.*
.env.*backup*
react/.env
server/.env
```

### **2. Pre-commit Hook**
Automatically prevents committing:
- Supabase URLs or keys
- Database passwords
- API keys
- .env files

**Location:** `.git/hooks/pre-commit`

**Test it:**
```bash
# Try to commit a file with a secret
echo "SUPABASE_URL=https://real-project.supabase.co" > test.txt
git add test.txt
git commit -m "test"

# Output: 🚨 DANGER: Potential secret found!
# Commit will be blocked
```

### **3. Environment Variable Validation**
Frontend code validates that secrets come from env vars:
```typescript
// ✅ GOOD: No fallback to real values
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL
if (!supabaseUrl) {
    console.warn('⚠️ Supabase not configured')
}

// ❌ BAD: Hardcoded fallback (NEVER DO THIS)
const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || 'https://real-project.supabase.co'
```

---

## 📝 How to Use Secrets

### **Local Development:**

1. **Copy the template:**
   ```bash
   cp env.template .env
   ```

2. **Fill in your real values:**
   ```bash
   # .env file
   DATABASE_TYPE=sqlite
   VITE_SUPABASE_URL=https://your-project.supabase.co
   VITE_SUPABASE_ANON_KEY=your-actual-anon-key
   ```

3. **Never commit .env:**
   ```bash
   # This is already gitignored, but double-check:
   git status
   # .env should NOT appear in the list
   ```

### **Production Deployment:**

1. **Add to AWS Secrets Manager:**
   ```bash
   # Via AWS Console
   AWS Console → Secrets Manager → deriv-ai/dev/creative-forge

   # Add these keys:
   DATABASE_URL
   VITE_SUPABASE_URL
   VITE_SUPABASE_ANON_KEY
   ```

2. **Reference in Terraform:**
   ```hcl
   # deployment/terraform/*/main.tf
   secrets = [
     for secret_name in [
       "DATABASE_URL",
       "VITE_SUPABASE_URL",
       "VITE_SUPABASE_ANON_KEY"
     ] : {
       name      = secret_name
       valueFrom = "${local.secret_arn}:${secret_name}::"
     }
   ]
   ```

---

## 🔍 Checking for Leaked Secrets

### **Manual Check:**
```bash
# Search for potential secrets in staged files
git diff --cached | grep -E "supabase\.co|eyJhbGci|sk-proj|postgres://"

# If anything shows up, remove it before committing!
```

### **Automated Check:**
The pre-commit hook runs automatically, but you can run it manually:
```bash
.git/hooks/pre-commit
```

### **Check Entire Codebase:**
```bash
# Search for Supabase references
grep -r "supabase\.co" --exclude-dir=node_modules --exclude-dir=.git .

# Search for API keys
grep -r "sk-proj-\|sk-ant-api\|AIzaSy" --exclude-dir=node_modules --exclude-dir=.git .

# If found outside of .env files, remove them!
```

---

## 🚑 Emergency: I Accidentally Committed Secrets!

### **If NOT pushed yet:**
```bash
# Undo the commit
git reset --soft HEAD~1

# Remove the secret from the file
# Edit the file to use env vars instead

# Re-commit
git add .
git commit -m "fix: use environment variables for secrets"
```

### **If already pushed:**

1. **Immediately rotate ALL secrets:**
   - Generate new Supabase keys
   - Update AWS Secrets Manager
   - Update your local `.env`

2. **Remove from git history:**
   ```bash
   # Use git-filter-repo or BFG Repo-Cleaner
   # This is complex - contact DevOps team!
   ```

3. **Update remote:**
   ```bash
   git push --force
   ```

---

## ✅ Best Practices

### **1. Use Placeholders in Documentation:**
```markdown
❌ BAD:
DATABASE_URL=postgres://user:actual_secret_pass@real-project.supabase.co:5432/db

✅ GOOD:
DATABASE_URL=postgres://[USER]:[PASSWORD]@[PROJECT-REF].supabase.co:5432/postgres
```

### **2. Validate Environment Variables:**
```typescript
// Always check if env vars are set
if (!import.meta.env.VITE_SUPABASE_URL) {
    throw new Error('VITE_SUPABASE_URL not configured')
}
```

### **3. Never Log Secrets:**
```typescript
❌ BAD:
console.log('API Key:', process.env.API_KEY)

✅ GOOD:
console.log('API Key:', process.env.API_KEY ? '✅ Set' : '❌ Missing')
```

### **4. Use Different Keys Per Environment:**
- Development: One set of Supabase keys
- Staging: Different keys
- Production: Different keys

---

## 📋 Required Environment Variables

### **Local Development (.env):**
```bash
# Database
DATABASE_TYPE=sqlite                    # or 'supabase'
DATABASE_URL=                           # Only if DATABASE_TYPE=supabase

# Supabase (only if using auth)
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=

# AI Providers
OPENAI_API_KEY=
GOOGLE_API_KEY=
ANTHROPIC_API_KEY=
FREEPIK_API_KEY=
```

### **Production (AWS Secrets Manager):**
All of the above, plus:
- `VITE_BASE_API_URL`
- `CORS_ORIGINS`
- Any additional API keys

---

## 🔄 Rotating Secrets

### **When to Rotate:**
- After accidental commit/exposure
- Every 90 days (recommended)
- When team member leaves
- After security incident

### **How to Rotate:**

1. **Generate new keys in Supabase:**
   - Dashboard → Settings → API
   - Click "Generate new anon key"

2. **Update AWS Secrets Manager:**
   ```bash
   # Via AWS Console
   AWS Console → Secrets Manager → [your-secret]
   Edit → Update key values → Save
   ```

3. **Update local .env:**
   ```bash
   # Update your .env file with new keys
   ```

4. **Restart application:**
   ```bash
   # Local
   make dev

   # Production
   # ECS will automatically pick up new secrets on next deployment
   ```

---

## 🎯 Summary

### **✅ DO:**
- Use `.env` files for local secrets (gitignored)
- Use AWS Secrets Manager for production
- Use placeholders in documentation
- Validate env vars are set
- Run pre-commit checks
- Use `env.template` for structure

### **❌ DON'T:**
- Commit `.env` files
- Hardcode secrets in code
- Use real secrets in documentation
- Bypass pre-commit hooks (unless emergency)
- Share secrets in chat/email
- Commit database passwords

---

## 📞 Help

**Questions about secrets?**
- Check this document first
- Contact DevOps team
- Review AWS Secrets Manager docs

**Found a leaked secret?**
1. Rotate it immediately
2. Notify security team
3. Update affected systems

---

**Last Updated:** October 16, 2025  
**Status:** Active - Pre-commit hook enabled

