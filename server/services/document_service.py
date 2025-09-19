"""
Document Processing Service for Trading Platform
Handles PDF and document analysis for campaign context extraction.
"""

import os
import logging
from typing import Dict, List, Optional, Any
import PyPDF2
import pdfplumber
from io import BytesIO
import re

logger = logging.getLogger(__name__)

class DocumentService:
    def __init__(self):
        self.supported_formats = ['.pdf', '.txt', '.docx']
        self.max_file_size = 10 * 1024 * 1024  # 10MB
    
    async def extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file using multiple methods"""
        try:
            text = ""
            
            # Method 1: Try pdfplumber first (better for complex layouts)
            try:
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
            except Exception as e:
                logger.warning(f"pdfplumber failed: {e}, trying PyPDF2")
            
            # Method 2: Fallback to PyPDF2
            if not text.strip():
                with open(file_path, 'rb') as file:
                    pdf_reader = PyPDF2.PdfReader(file)
                    for page in pdf_reader.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
            
            return text.strip()
            
        except Exception as e:
            logger.error(f"Error extracting text from PDF: {e}")
            raise
    
    async def extract_text_from_file(self, file_path: str) -> str:
        """Extract text from various file formats"""
        file_ext = os.path.splitext(file_path)[1].lower()
        
        if file_ext == '.pdf':
            return await self.extract_text_from_pdf(file_path)
        elif file_ext == '.txt':
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")
    
    def analyze_campaign_context(self, text: str) -> Dict[str, Any]:
        """Analyze extracted text for campaign context"""
        try:
            # Clean and normalize text
            cleaned_text = self._clean_text(text)
            
            # Extract key information
            analysis = {
                "word_count": len(cleaned_text.split()),
                "char_count": len(cleaned_text),
                "key_topics": self._extract_key_topics(cleaned_text),
                "target_audience": self._identify_target_audience(cleaned_text),
                "campaign_goals": self._identify_campaign_goals(cleaned_text),
                "brand_voice": self._analyze_brand_voice(cleaned_text),
                "compliance_notes": self._check_compliance_issues(cleaned_text),
                "summary": self._generate_summary(cleaned_text)
            }
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing campaign context: {e}")
            raise
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove extra whitespace and normalize
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'\n+', '\n', text)
        
        # Remove common PDF artifacts
        text = re.sub(r'[^\w\s\.\,\!\?\;\:\-\(\)\[\]\{\}\"\'\/\@\#\$\%\&\*\+\=\<\>\|\\]', '', text)
        
        return text.strip()
    
    def _extract_key_topics(self, text: str) -> List[str]:
        """Extract key topics from text"""
        # Common trading/finance keywords
        trading_keywords = [
            'trading', 'investment', 'finance', 'market', 'stocks', 'forex', 'crypto',
            'portfolio', 'risk', 'profit', 'loss', 'strategy', 'analysis', 'chart',
            'broker', 'platform', 'account', 'deposit', 'withdrawal', 'leverage'
        ]
        
        found_topics = []
        text_lower = text.lower()
        
        for keyword in trading_keywords:
            if keyword in text_lower:
                found_topics.append(keyword)
        
        return found_topics
    
    def _identify_target_audience(self, text: str) -> List[str]:
        """Identify target audience from text"""
        audience_indicators = {
            'beginners': ['beginner', 'new', 'start', 'learn', 'education', 'tutorial'],
            'experienced': ['advanced', 'professional', 'expert', 'experienced', 'pro'],
            'day_traders': ['day trading', 'scalping', 'short term', 'intraday'],
            'swing_traders': ['swing trading', 'medium term', 'position trading'],
            'long_term': ['long term', 'investment', 'buy and hold', 'portfolio'],
            'crypto_traders': ['crypto', 'bitcoin', 'cryptocurrency', 'blockchain'],
            'forex_traders': ['forex', 'currency', 'fx', 'foreign exchange']
        }
        
        identified_audiences = []
        text_lower = text.lower()
        
        for audience, indicators in audience_indicators.items():
            if any(indicator in text_lower for indicator in indicators):
                identified_audiences.append(audience)
        
        return identified_audiences
    
    def _identify_campaign_goals(self, text: str) -> List[str]:
        """Identify campaign goals from text"""
        goal_indicators = {
            'user_acquisition': ['sign up', 'register', 'join', 'new users', 'acquisition'],
            'education': ['learn', 'education', 'training', 'tutorial', 'guide'],
            'engagement': ['engage', 'interact', 'community', 'social', 'share'],
            'retention': ['retain', 'loyalty', 'existing', 'current users'],
            'conversion': ['convert', 'upgrade', 'premium', 'pro', 'subscription'],
            'brand_awareness': ['awareness', 'brand', 'recognition', 'visibility']
        }
        
        identified_goals = []
        text_lower = text.lower()
        
        for goal, indicators in goal_indicators.items():
            if any(indicator in text_lower for indicator in indicators):
                identified_goals.append(goal)
        
        return identified_goals
    
    def _analyze_brand_voice(self, text: str) -> Dict[str, Any]:
        """Analyze brand voice and tone"""
        # Analyze tone indicators
        tone_indicators = {
            'professional': ['professional', 'expert', 'advanced', 'sophisticated'],
            'friendly': ['friendly', 'welcome', 'helpful', 'supportive'],
            'educational': ['learn', 'education', 'teach', 'guide', 'tutorial'],
            'confident': ['confident', 'proven', 'successful', 'reliable'],
            'innovative': ['innovative', 'cutting-edge', 'advanced', 'modern']
        }
        
        identified_tones = []
        text_lower = text.lower()
        
        for tone, indicators in tone_indicators.items():
            if any(indicator in text_lower for indicator in indicators):
                identified_tones.append(tone)
        
        # Analyze sentence structure for formality
        sentences = re.split(r'[.!?]+', text)
        avg_sentence_length = sum(len(s.split()) for s in sentences) / len(sentences) if sentences else 0
        
        formality = 'formal' if avg_sentence_length > 15 else 'casual'
        
        return {
            'tones': identified_tones,
            'formality': formality,
            'avg_sentence_length': avg_sentence_length
        }
    
    def _check_compliance_issues(self, text: str) -> List[str]:
        """Check for potential compliance issues in the text"""
        issues = []
        text_lower = text.lower()
        
        # Check for prohibited phrases
        prohibited_patterns = [
            r'guaranteed\s+(profit|return|success)',
            r'risk-free',
            r'get\s+rich\s+quick',
            r'safe\s+(trading|investment)',
            r'beat\s+the\s+market'
        ]
        
        for pattern in prohibited_patterns:
            if re.search(pattern, text_lower):
                issues.append(f"Contains potentially prohibited phrase: {pattern}")
        
        return issues
    
    def _generate_summary(self, text: str) -> str:
        """Generate a summary of the text"""
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if len(sentences) <= 3:
            return text
        
        # Take first few sentences as summary
        summary_sentences = sentences[:3]
        return '. '.join(summary_sentences) + '.'
    
    async def process_document(self, file_path: str) -> Dict[str, Any]:
        """Process a document and return analysis"""
        try:
            # Validate file
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"File not found: {file_path}")
            
            file_size = os.path.getsize(file_path)
            if file_size > self.max_file_size:
                raise ValueError(f"File too large: {file_size} bytes (max: {self.max_file_size})")
            
            # Extract text
            text = await self.extract_text_from_file(file_path)
            
            if not text.strip():
                raise ValueError("No text content found in document")
            
            # Analyze context
            analysis = self.analyze_campaign_context(text)
            
            return {
                "success": True,
                "file_path": file_path,
                "extracted_text": text,
                "analysis": analysis,
                "file_size": file_size
            }
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            return {
                "success": False,
                "error": str(e),
                "file_path": file_path
            }

# Global instance
document_service = DocumentService()
