# 🔐 Quick Security Checklist

Use this before committing ANY changes:

## ✅ Pre-Commit Checklist

- [ ] No `.env` files staged (`git status` should not show `.env*`)
- [ ] No hardcoded passwords or API keys in code
- [ ] All secrets use environment variables
- [ ] Pre-commit hook is enabled (`.git/hooks/pre-commit` exists and is executable)
- [ ] Documentation uses placeholders like `[YOUR-PASSWORD]`, not real values

## 🔍 Quick Check Commands

```bash
# 1. Check what's staged
git status

# 2. Search for potential secrets in staged files
git diff --cached | grep -iE "password|secret|api.?key|token"

# 3. Ensure .env files are gitignored
git check-ignore .env .env.local react/.env
# Should output the files (means they're ignored)

# 4. Test pre-commit hook
.git/hooks/pre-commit
# Should output: ✅ Pre-commit check passed
```

## 🚨 If You Find Secrets

**Before committing:**
1. Remove the secret from the code
2. Use environment variables instead
3. Add to `.env` file (gitignored)
4. Update `env.template` with placeholder

**If already committed (but NOT pushed):**
```bash
git reset --soft HEAD~1
# Fix the files
git add .
git commit -m "your message"
```

**If already pushed:**
1. ⚠️ **IMMEDIATELY** rotate all exposed secrets
2. Contact security team
3. Use `git-filter-repo` to remove from history

## 📋 Required Files

- ✅ `.env` (local secrets - gitignored)
- ✅ `env.template` (structure only - committed)
- ✅ `.gitignore` (includes `.env*` patterns)
- ✅ `.git/hooks/pre-commit` (executable hook)

## 🎯 Safe to Commit

- ✅ `env.template` with placeholders
- ✅ Documentation with `[PLACEHOLDER]` format
- ✅ Code using `import.meta.env.VITE_*` or `os.getenv()`
- ✅ Terraform files referencing Secrets Manager

## ❌ NEVER Commit

- ❌ `.env` or `.env.local` files
- ❌ Files with real database connection strings
- ❌ Files with API keys or passwords
- ❌ Backup files with secrets
- ❌ Test scripts with hardcoded credentials

---

**Last check before push:**
```bash
# View your commit
git show HEAD

# If you see any real secrets, DO NOT PUSH
# Reset and fix:
git reset --soft HEAD~1
```

**When in doubt:** Use `--no-verify` only if you're 100% sure there are no secrets!

