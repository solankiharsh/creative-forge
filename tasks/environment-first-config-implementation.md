# Environment-First Config System Implementation Plan

## Problem Statement
Currently, the config_service creates a config.toml file with empty API keys on first startup, causing tool_service initialization to fail. Users must manually go to settings and save API keys even though they exist in environment variables. This is especially problematic in production deployments where secrets are managed via environment variables.

## Solution: Environment-First Approach
Implement Option 3 - Environment variables take precedence over config file. This is the cloud-native, production-ready approach used by modern applications.

## Implementation Checklist

### Task 1: Add Environment Variable Loading Method to ConfigService
- [ ] Add _load_env_vars_into_config() method to ConfigService class
- [ ] Map environment variable names to provider names (OPENAI_API_KEY -> openai.api_key)
- [ ] Handle special cases like discord_midjourney (bot_token, application_id, etc.)
- [ ] Use loguru for logging instead of print statements
- [ ] Log which API keys were found in environment (mask sensitive values)

### Task 2: Modify ConfigService.initialize() to Load Env Vars First
- [ ] Call _load_env_vars_into_config() at the start of initialize()
- [ ] Load config file if it exists (optional now, not required)
- [ ] Merge config file with env vars (env vars take precedence)
- [ ] Remove the automatic config file creation on first run
- [ ] Update logging to use loguru throughout
- [ ] Ensure creativeforge URL is always correct from env vars

### Task 3: Update ConfigService.get_config() Method
- [ ] Ensure it always checks env vars first before returning
- [ ] No need to read file again, just return app_config (already merged)
- [ ] Keep the creativeforge URL update logic

### Task 4: Update ConfigService.update_config() Method
- [ ] Keep existing functionality (allows UI to save overrides)
- [ ] Update to merge with env vars after loading from file
- [ ] Ensure env vars still take precedence even after UI updates
- [ ] Add logging for config updates

### Task 5: Add Validation and Error Handling
- [ ] Add validation method _validate_config() to check for missing critical keys
- [ ] Log warnings for missing API keys (dont crash)
- [ ] Add clear error messages that explain environment-first approach
- [ ] Never expose actual API key values in logs (only show if present/absent)

### Task 6: Update Tool Service to Handle Missing Keys Gracefully
- [ ] Modify tool_service.initialize() to log warnings instead of failing silently
- [ ] Add detailed logging showing which providers/tools were registered
- [ ] Add logging showing which providers were skipped (no API key)
- [ ] Use loguru for all logging

### Task 7: Update Startup Logging in main.py
- [ ] Update existing logging to clarify environment-first approach
- [ ] Add clear messages about which API keys are available
- [ ] Remove emoji from logs (as per requirements)
- [ ] Ensure all logging uses proper security practices (mask sensitive data)

### Task 8: Testing
- [ ] Test with only environment variables (no config file)
- [ ] Test with only config file (no env vars)
- [ ] Test with both (env vars should win)
- [ ] Test with partial env vars (some providers only)
- [ ] Verify tools are registered correctly in each scenario
- [ ] Verify no API keys are exposed in logs

### Task 9: Documentation
- [ ] Add comments explaining environment-first approach in config_service.py
- [ ] Update .env file with clear instructions
- [ ] Add docstrings to all new methods
- [ ] Document the precedence order (env > file > defaults)

### Task 10: Security Review
- [ ] Verify no API keys are logged in plain text
- [ ] Verify no API keys are exposed in error messages
- [ ] Verify config file permissions are secure
- [ ] Verify environment variables are properly isolated
- [ ] Double-check all logging masks sensitive information

## Success Criteria
- Server starts successfully with only env vars (no config file needed)
- Tools are registered immediately on first startup
- No need to visit settings page to activate API keys
- Environment variable changes take effect on restart (no file deletion needed)
- Config file is optional, not required
- All API keys remain secure (never logged in plain text)
- Clear logging shows which providers are active
- System works in production deployment (AWS ECS/Docker)

## Review Section

### What We Built
An environment-first configuration system that prioritizes environment variables over config files. This is the industry-standard approach used by cloud-native applications.

### How It Works
1. Server starts
2. ConfigService reads environment variables first
3. Loads these values into app_config
4. Optionally reads config.toml if it exists
5. Merges config file with env vars (env vars win)
6. ToolService initializes with populated API keys
7. Tools are registered immediately
8. System is ready to use

### Why Environment-First
- Cloud platforms use environment variables for secrets
- Secrets rotation is easy
- No file system dependencies
- No stale config files
- Secure by default
- Works in all environments with same code
