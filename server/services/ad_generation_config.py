"""
Ad Generation Configuration Service
Handles configuration for the ad generation system
"""
import os
from typing import Dict, Any, List, Optional
from services.config_service import config_service

class AdGenerationConfig:
    def __init__(self):
        self.config = {}
        self._load_config()
    
    def _load_config(self):
        """Load ad generation configuration from config service"""
        try:
            # Get ad generation config from main config
            self.config = config_service.app_config.get('ad_generation', {})
            
            # Set defaults if not configured
            self.config.setdefault('enabled', True)
            self.config.setdefault('default_target_audience', 'beginner_traders')
            self.config.setdefault('default_campaign_goal', 'user_acquisition')
            self.config.setdefault('max_headlines_per_generation', 10)
            self.config.setdefault('max_social_ads_per_generation', 10)
            self.config.setdefault('max_big_ideas_per_generation', 5)
            self.config.setdefault('strict_compliance_mode', True)
            self.config.setdefault('auto_compliance_check', True)
            self.config.setdefault('compliance_score_threshold', 70)
            self.config.setdefault('max_context_memory_items', 100)
            self.config.setdefault('context_memory_retention_days', 30)
            self.config.setdefault('max_ab_test_variants', 5)
            self.config.setdefault('default_test_duration_days', 7)
            
            # Load compliance rules
            self.compliance_config = config_service.app_config.get('compliance', {})
            self._load_compliance_defaults()
            
            # Load document processing config
            self.document_config = config_service.app_config.get('document_processing', {})
            self._load_document_defaults()
            
        except Exception as e:
            print(f"Error loading ad generation config: {e}")
            self._load_defaults()
    
    def _load_compliance_defaults(self):
        """Load default compliance rules"""
        self.compliance_config.setdefault('prohibited_phrases', [
            "guaranteed profits", "risk-free trading", "get rich quick",
            "safe winning", "beat the market", "insider tips",
            "don't miss out", "limited time offers"
        ])
        
        self.compliance_config.setdefault('required_disclaimers', [
            "Trading involves risk",
            "Past performance doesn't guarantee future results",
            "Only invest what you can afford to lose",
            "Trade responsibly"
        ])
        
        self.compliance_config.setdefault('compliance_safe_phrases', [
            "Learn to trade", "Build skills", "Make informed decisions",
            "Trade responsibly", "Educational content", "Risk management",
            "Long-term success"
        ])
        
        self.compliance_config.setdefault('scoring_thresholds', {
            'green': 90,
            'yellow': 70,
            'red': 0
        })
    
    def _load_document_defaults(self):
        """Load default document processing settings"""
        self.document_config.setdefault('max_file_size_mb', 10)
        self.document_config.setdefault('supported_formats', ['pdf', 'txt', 'docx'])
        self.document_config.setdefault('extract_key_topics', True)
        self.document_config.setdefault('extract_target_audience', True)
        self.document_config.setdefault('generate_summary', True)
        self.document_config.setdefault('max_summary_length', 500)
    
    def _load_defaults(self):
        """Load default configuration if config service fails"""
        self.config = {
            'enabled': True,
            'default_target_audience': 'beginner_traders',
            'default_campaign_goal': 'user_acquisition',
            'max_headlines_per_generation': 10,
            'max_social_ads_per_generation': 10,
            'max_big_ideas_per_generation': 5,
            'strict_compliance_mode': True,
            'auto_compliance_check': True,
            'compliance_score_threshold': 70,
            'max_context_memory_items': 100,
            'context_memory_retention_days': 30,
            'max_ab_test_variants': 5,
            'default_test_duration_days': 7
        }
        self._load_compliance_defaults()
        self._load_document_defaults()
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value"""
        return self.config.get(key, default)
    
    def get_compliance_rule(self, rule_type: str) -> List[str]:
        """Get compliance rules by type"""
        return self.compliance_config.get(rule_type, [])
    
    def get_compliance_threshold(self, level: str) -> int:
        """Get compliance score threshold"""
        thresholds = self.compliance_config.get('scoring_thresholds', {})
        return thresholds.get(level, 0)
    
    def get_document_setting(self, key: str, default: Any = None) -> Any:
        """Get document processing setting"""
        return self.document_config.get(key, default)
    
    def is_enabled(self) -> bool:
        """Check if ad generation is enabled"""
        return self.config.get('enabled', True)
    
    def is_strict_compliance(self) -> bool:
        """Check if strict compliance mode is enabled"""
        return self.config.get('strict_compliance_mode', True)
    
    def get_max_content_count(self, content_type: str) -> int:
        """Get maximum content count for generation type"""
        type_mapping = {
            'headlines': 'max_headlines_per_generation',
            'ads': 'max_social_ads_per_generation',
            'big_ideas': 'max_big_ideas_per_generation'
        }
        key = type_mapping.get(content_type, 'max_headlines_per_generation')
        return self.config.get(key, 10)
    
    def get_environment_override(self, key: str, default: Any = None) -> Any:
        """Get configuration value with environment variable override"""
        env_key = f"AD_GENERATION_{key.upper()}"
        return os.getenv(env_key, self.config.get(key, default))

# Create singleton instance
ad_generation_config = AdGenerationConfig()
