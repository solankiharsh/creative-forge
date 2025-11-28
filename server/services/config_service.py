import copy
import os
import traceback
import aiofiles
import toml
from typing import Dict, TypedDict, Literal, Optional
from loguru import logger


class ModelConfig(TypedDict, total=False):
    type: Literal["text", "image", "video"]
    is_custom: Optional[bool]
    is_disabled: Optional[bool]


class ProviderConfig(TypedDict, total=False):
    url: str
    api_key: str
    max_tokens: int
    models: Dict[str, ModelConfig]
    is_custom: Optional[bool]


AppConfig = Dict[str, ProviderConfig]


DEFAULT_PROVIDERS_CONFIG: AppConfig = {
    'creativeforge': {
        'models': {},
        'url': os.getenv('BASE_API_URL', 'https://creativeforge.app').rstrip('/')
        + '/api/v1/',
        'api_key': '',
        'max_tokens': 8192,
    },
    'comfyui': {
        'models': {},
        'url': 'http://127.0.0.1:8188',
        'api_key': '',
    },
    'ollama': {
        'models': {},
        'url': 'http://localhost:11434',
        'api_key': '',
        'max_tokens': 8192,
    },
    'openai': {
        'models': {
            'gpt-5-chat-latest': {'type': 'text'},
            'gpt-5': {'type': 'text'},
            'gpt-5-mini': {'type': 'text'},
            'gpt-5-2025-08-07': {'type': 'text'},
            'gpt-4.1': {'type': 'text'},
            'gpt-4o': {'type': 'text'},
            'gpt-4o-mini': {'type': 'text'},
            'gpt-image-1': {'type': 'image'},
        },
        'url': 'https://api.openai.com/v1/',
        'api_key': '',
        'max_tokens': 8192,
    },
    'google': {
        'models': {
            # Text models - Gemini 3 Series
            'gemini-3-pro-preview': {'type': 'text', 'supports_thinking': True, 'max_context': 1000000, 'max_output': 64000, 'description': 'Gemini 3 Pro: Our most intelligent model, the best in the world for multimodal understanding, all built on state-of-the-art reasoning.'},
            # Text models - Gemini 2.5 Series
            'gemini-2.5-flash': {'type': 'text', 'description': 'Gemini 2.5 Flash: Our most balanced model, with a 1 million token context window and more.'},
            'gemini-2.5-pro': {'type': 'text', 'description': 'Gemini 2.5 Pro: Our powerful reasoning model, which excels at coding and complex reasonings tasks.'},
            'gemini-2.5-flash-lite': {'type': 'text', 'description': 'Gemini 2.5 Flash-Lite: Our fastest and most cost-efficient multimodal model with great performance for high-frequency tasks.'},
            # Image models
            'imagen-4.0-generate-preview-06-06': {'type': 'image', 'description': 'Imagen 4: High-fidelity image generation.'},
            'gemini-2-5-flash-image-preview': {'type': 'image', 'description': 'Gemini 2.5 Flash (Nano Banana): Generate and edit highly contextual images natively.'},
            'gemini-3-pro-image-preview': {'type': 'image', 'description': 'Gemini 3 Pro (Nano Banana Pro): State-of-the-art image generation and editing model.'},
            # Video models
            'veo-3.0-generate-preview': {'type': 'video', 'description': 'Veo 3.1: Our state-of-the-art video generation model, with native audio.'},
        },
        'url': 'https://generativelanguage.googleapis.com/v1beta',
        'api_key': '',
        'is_custom': True,
        'max_tokens': 8192,
    },
    'anthropic': {
        'models': {
            'claude-3-5-sonnet-20241022': {'type': 'text'},
            'claude-sonnet-4.5': {'type': 'text'},
            'claude-sonnet-4': {'type': 'text'},
            'claude-3.7-sonnet': {'type': 'text'},
            'claude-3-5-haiku-20241022': {'type': 'text'},
            'claude-3-opus-20240229': {'type': 'text'},
            'anthropic/claude-sonnet-4': {'type': 'text'},
            'anthropic/claude-sonnet-4.5': {'type': 'text'},
            'anthropic/claude-3.7-sonnet': {'type': 'text'},
        },
        'url': 'https://api.anthropic.com',
        'api_key': '',
        'max_tokens': 8192,
    },
    'freepik': {
        'models': {
            # Video models
            'freepik-video-animate': {'type': 'video'},
            'freepik-kling-v2-5-pro': {'type': 'video'},
            'freepik-minimax-hailuo-02-768p': {'type': 'video'},
            'freepik-minimax-hailuo-02-1080p': {'type': 'video'},
            'freepik-wan-v2-2-720p': {'type': 'video'},
            'freepik-wan-v2-2-580p': {'type': 'video'},
            'freepik-wan-v2-2-480p': {'type': 'video'},
            # Image models
            'freepik-seedream-v4': {'type': 'image'},
            'freepik-imagen3': {'type': 'image'},
            'freepik-gemini-2-5-flash': {'type': 'image'},
        },
        'url': 'https://api.freepik.com',
        'api_key': os.getenv('FREEPIK_API_KEY', ''),
        'is_custom': True,
    },
    'replicate': {
        'models': {
            'qwen/qwen-image': {'type': 'image'},
            'recraft-ai/recraft-v3': {'type': 'image'},
            'doubao/doubao-seedream-3-0-t2i-250415': {'type': 'image'},
            'black-forest-labs/flux-1.1-pro': {'type': 'image'},
            'black-forest-labs/flux-kontext-max': {'type': 'image'},
            'black-forest-labs/flux-kontext-pro': {'type': 'image'},
            'ideogram-ai/ideogram-v3-balanced': {'type': 'image'},
        },
        'url': 'https://api.replicate.com/v1/',
        'api_key': os.getenv('REPLICATE_API_KEY', ''),
        'is_custom': True,
    },
}

SERVER_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
USER_DATA_DIR = os.path.abspath(os.getenv(
    "USER_DATA_DIR",
    os.path.join(SERVER_DIR, "user_data"),
))
FILES_DIR = os.path.abspath(os.path.join(USER_DATA_DIR, "files"))


IMAGE_FORMATS = (
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tiff",
    ".tif",
    ".webp",
)
VIDEO_FORMATS = (
    ".mp4",
    ".avi",
    ".mkv",
    ".mov",
    ".wmv",
    ".flv",
)


class ConfigService:
    def __init__(self):
        self.app_config: AppConfig = copy.deepcopy(DEFAULT_PROVIDERS_CONFIG)
        self.config_file = os.getenv(
            "CONFIG_PATH", os.path.join(USER_DATA_DIR, "config.toml")
        )
        self.initialized = False

    def _get_creativeforge_url(self) -> str:
        """Get the correct creativeforge URL"""
        return (
            os.getenv('BASE_API_URL', 'https://creativeforge.app').rstrip('/')
            + '/api/v1/'
        )

    def _load_openai_google_from_env(self) -> None:
        """
        Load OpenAI and Google API keys from environment variables.
        This ensures WhatsApp ad generation works immediately on startup.
        
        Environment variables take precedence over config file values.
        
        Environment variables checked:
        - OPENAI_API_KEY: Maps to openai.api_key
        - GOOGLE_API_KEY: Maps to google.api_key (general use)
        - GOOGLE_TEMPLATE_API_KEY: Maps to google.template_api_key (template-specific)
        """
        openai_key = os.getenv('OPENAI_API_KEY')
        google_key = os.getenv('GOOGLE_API_KEY')
        google_template_key = os.getenv('GOOGLE_TEMPLATE_API_KEY')
        
        if openai_key:
            self.app_config['openai']['api_key'] = openai_key
            masked_key = openai_key[:10] + '...' if len(openai_key) > 10 else '***'
            logger.info(f"✅ Loaded OpenAI API key from environment: {masked_key}")
        else:
            logger.debug("OPENAI_API_KEY not found in environment variables")
        
        if google_key:
            self.app_config['google']['api_key'] = google_key
            masked_key = google_key[:10] + '...' if len(google_key) > 10 else '***'
            logger.info(f"✅ Loaded Google API key from environment: {masked_key}")
        else:
            logger.debug("GOOGLE_API_KEY not found in environment variables")
        
        # Load template-specific Google API key
        if google_template_key:
            self.app_config['google']['template_api_key'] = google_template_key
            masked_key = google_template_key[:10] + '...' if len(google_template_key) > 10 else '***'
            logger.info(f"✅ Loaded Google Template API key from environment: {masked_key}")
        else:
            logger.debug("GOOGLE_TEMPLATE_API_KEY not set - templates will use regular Google API key")
    
    def _load_other_providers_from_env(self) -> None:
        """
        Load other provider API keys from environment variables.
        Environment variables take precedence over config file values.
        """
        # Anthropic
        anthropic_key = os.getenv('ANTHROPIC_API_KEY')
        if anthropic_key:
            if 'anthropic' not in self.app_config:
                self.app_config['anthropic'] = copy.deepcopy(DEFAULT_PROVIDERS_CONFIG.get('anthropic', {}))
            self.app_config['anthropic']['api_key'] = anthropic_key
            masked_key = anthropic_key[:10] + '...' if len(anthropic_key) > 10 else '***'
            logger.info(f"✅ Loaded Anthropic API key from environment: {masked_key}")
        
        # Freepik (already loaded in DEFAULT_PROVIDERS_CONFIG, but override if env var exists)
        freepik_key = os.getenv('FREEPIK_API_KEY')
        if freepik_key:
            if 'freepik' not in self.app_config:
                self.app_config['freepik'] = copy.deepcopy(DEFAULT_PROVIDERS_CONFIG.get('freepik', {}))
            self.app_config['freepik']['api_key'] = freepik_key
            masked_key = freepik_key[:10] + '...' if len(freepik_key) > 10 else '***'
            logger.info(f"✅ Loaded Freepik API key from environment: {masked_key}")
        
        # Replicate
        replicate_key = os.getenv('REPLICATE_API_KEY')
        if replicate_key:
            if 'replicate' not in self.app_config:
                self.app_config['replicate'] = copy.deepcopy(DEFAULT_PROVIDERS_CONFIG.get('replicate', {}))
            self.app_config['replicate']['api_key'] = replicate_key
            masked_key = replicate_key[:10] + '...' if len(replicate_key) > 10 else '***'
            logger.info(f"✅ Loaded Replicate API key from environment: {masked_key}")

    async def initialize(self) -> None:
        try:
            # Ensure the user_data directory exists
            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)

            # Load API keys from environment variables first (before config file)
            # This ensures env vars are always used, even if config file doesn't exist
            logger.info("Loading API keys from environment variables")
            self._load_openai_google_from_env()
            self._load_other_providers_from_env()  # Load Anthropic, Replicate, Freepik, etc.

            # Check if config file exists
            if not self.exists_config():
                logger.info(
                    f"Config file not found at {self.config_file}, creating default configuration"
                )
                # Create default config file with env vars already populated
                with open(self.config_file, "w") as f:
                    toml.dump(self.app_config, f)
                logger.info(f"Default config file created at {self.config_file}")
                logger.info("API keys loaded from environment variables (if available)")
                logger.info("Other providers require configuration through Settings UI")
                self.initialized = True
                return

            # Config file exists - load it first, then env vars will override
            logger.info(f"Loading existing config file from {self.config_file}")
            async with aiofiles.open(self.config_file, "r") as f:
                content = await f.read()
                config: AppConfig = toml.loads(content)
            
            for provider, provider_config in config.items():
                if provider not in DEFAULT_PROVIDERS_CONFIG:
                    provider_config['is_custom'] = True
                self.app_config[provider] = provider_config
                # image/video models are hardcoded in the default provider config
                provider_models = DEFAULT_PROVIDERS_CONFIG.get(provider, {}).get(
                    'models', {}
                )
                for model_name, model_config in provider_config.get(
                    'models', {}
                ).items():
                    # Only text model can be self added
                    if (
                        model_config.get('type') == 'text'
                        and model_name not in provider_models
                    ):
                        provider_models[model_name] = model_config
                        provider_models[model_name]['is_custom'] = True
                self.app_config[provider]['models'] = provider_models

            logger.info("Config file loaded successfully")
            
            # Now load env vars again to override config file values (env vars take precedence)
            logger.info("Loading environment variables (will override config file values)")
            self._load_openai_google_from_env()
            
            # Also load other provider keys from env if they exist
            self._load_other_providers_from_env()

            # ensure creativeforge URL is always correct
            if 'creativeforge' in self.app_config:
                self.app_config['creativeforge']['url'] = self._get_creativeforge_url()
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            traceback.print_exc()
        finally:
            self.initialized = True

    def get_config(self) -> AppConfig:
        if 'creativeforge' in self.app_config:
            self.app_config['creativeforge']['url'] = self._get_creativeforge_url()
        return self.app_config

    async def update_config(self, data: AppConfig) -> Dict[str, str]:
        try:
            if 'creativeforge' in data:
                data['creativeforge']['url'] = self._get_creativeforge_url()

            os.makedirs(os.path.dirname(self.config_file), exist_ok=True)
            with open(self.config_file, "w") as f:
                toml.dump(data, f)
            self.app_config = data

            return {
                "status": "success",
                "message": "Configuration updated successfully",
            }
        except Exception as e:
            traceback.print_exc()
            return {"status": "error", "message": str(e)}

    def exists_config(self) -> bool:
        return os.path.exists(self.config_file)


config_service = ConfigService()
