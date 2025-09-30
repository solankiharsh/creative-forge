# Creative Forge - Simplified Configuration Guide

## Overview
This guide provides a simplified configuration for Creative Forge, optimized for generating **9 images with headlines** using the ad-generator settings pattern.

## 🎯 Core Configuration for 9 Images

### Essential Environment Variables
```bash
# Core API Keys (REQUIRED)
OPENAI_API_KEY=your_openai_api_key_here          # For headlines and text generation
GOOGLE_API_KEY=your_google_api_key_here          # For image generation (Imagen)

# Campaign Settings (OPTIMIZED FOR 9 IMAGES)
TOTAL_CONCEPT_VARIANTS=3                         # Number of concept variants
ITEMS_PER_VARIANT=3                              # Items per variant
# Result: 3 × 3 = 9 total images with headlines

# Image Generation Settings
IMAGE_ASPECT_RATIO=1:1                           # Square format (optimal for social media)
MAX_IMAGE_WORKERS=3                              # Parallel processing
IMAGE_GENERATION_TIMEOUT=60                      # Timeout in seconds
```

## 🔧 Configuration Priority

1. **Environment Variables** (Deployment) - Highest priority
2. **config.toml file** (Local development) - Medium priority  
3. **UI Settings** (User overrides) - Lowest priority

## 📋 AWS Secrets Manager Setup

### Required Secrets for 9 Image Generation:
```bash
# Core Requirements
OPENAI_API_KEY
GOOGLE_API_KEY

# Optional Enhancements
ANTHROPIC_API_KEY
RECRAFT_API_KEY
FREEPIK_API_KEY
LITELLM_API_KEY
LITELLM_BASE_URL
```

### Terraform Integration:
- All secrets are automatically injected as environment variables
- No manual configuration needed in deployment
- UI auto-fills from environment variables
- Users can override any setting through the UI

## 🎨 Frontend Configuration

### Default Settings:
- **Number of Ads**: 9 (updated from 5)
- **Aspect Ratio**: 1:1 Square (optimal for social media)
- **Auto-fill**: Enabled from environment variables
- **Override**: Users can change any setting via UI

### Available Options:
- Ads: 1-9 (increased from 1-5)
- Aspect Ratios: 1:1, 4:3, 3:4, 16:9, 9:16
- Auto-fill from environment variables
- Manual override capability

## 🚀 Backend Configuration

### Updated Limits:
- **Maximum Ads**: 9 (increased from 5)
- **Validation**: Updated to support 1-9 ads
- **Error Messages**: Updated to reflect new limits

### API Endpoints:
- `/api/ad-generation/generate-ads-enhanced` - Main endpoint for 9 image generation
- `/api/config/env-defaults` - Environment variable auto-fill
- All endpoints support the new 9-image limit

## 📊 Generation Workflow

### For 9 Images with Headlines:
1. **Concept Generation**: 3 different concept variants
2. **Item Generation**: 3 items per variant
3. **Total Output**: 3 × 3 = 9 images with headlines
4. **Processing**: Parallel image generation with 3 workers
5. **Storage**: Final composed images saved to file system

### Configuration Flow:
```
Environment Variables → Auto-fill UI → User Override → Generation
```

## 🔍 Environment Variable Categories

### 1. Core Application (Required)
- `BASE_API_URL`, `SITE_URL`, `API_HOST`, `API_PORT`
- `USER_DATA_DIR`, `CONFIG_PATH`

### 2. API Keys (Core + Optional)
- **Core**: `OPENAI_API_KEY`, `GOOGLE_API_KEY`
- **Optional**: `ANTHROPIC_API_KEY`, `RECRAFT_API_KEY`, `FREEPIK_API_KEY`

### 3. Generation Settings
- `TOTAL_CONCEPT_VARIANTS=3`
- `ITEMS_PER_VARIANT=3`
- `IMAGE_ASPECT_RATIO=1:1`
- `MAX_IMAGE_WORKERS=3`

### 4. Feature Flags
- `ENABLE_TREE_OF_THOUGHTS=true`
- `ENABLE_PARALLEL_IMAGE_GENERATION=true`
- `ENABLE_IMAGE_COMPLIANCE=true`

### 5. Optional Services
- Supabase, Langfuse, ComfyUI, Ollama, Discord Midjourney

## 🎯 Simplified Usage

### For AWS Secrets Manager:
1. Add all API keys to AWS Secrets Manager
2. Terraform automatically injects them as environment variables
3. No manual configuration needed
4. UI auto-fills from environment variables

### For Local Development:
1. Copy `.env.example` to `.env`
2. Fill in your API keys
3. Run the application
4. Settings auto-fill from environment variables

### For Production:
1. All secrets managed by Terraform
2. Environment variables automatically available
3. UI provides override capability
4. Settings persist in config.toml

## 📈 Benefits of This Configuration

1. **Simplified Setup**: Only 2 core API keys required
2. **Auto-fill**: Environment variables automatically populate UI
3. **Override Capability**: Users can change any setting
4. **9 Image Support**: Optimized for 9 images with headlines
5. **Flexible**: Supports 1-9 images as needed
6. **Production Ready**: Works with AWS Secrets Manager
7. **Local Development**: Works with .env files

## 🔧 Troubleshooting

### Common Issues:
1. **Missing API Keys**: Check environment variables are set
2. **Auto-fill Not Working**: Verify environment variable names match
3. **Generation Fails**: Check API key validity and limits
4. **Images Not Saving**: Verify USER_DATA_DIR path is correct

### Debug Steps:
1. Check environment variables: `echo $OPENAI_API_KEY`
2. Verify .env file exists and is loaded
3. Check UI auto-fill status
4. Review application logs for errors

## 📝 Next Steps

1. **Deploy**: Use the updated configuration with 9-image support
2. **Test**: Generate 9 images with headlines
3. **Customize**: Adjust settings as needed via UI
4. **Scale**: Add more API keys for enhanced features

This configuration provides a complete, simplified setup for generating 9 images with headlines while maintaining flexibility and ease of use.
