"""
Debug utility to monitor agent behavior and detect refusals
"""
import json
import re
from typing import Dict, Any, Optional
from utils.logger_config import logger


def log_agent_message(message: Dict[str, Any], context: str = ""):
    """Log agent messages for debugging"""
    content = message.get('content', '')
    role = message.get('role', 'unknown')
    
    logger.info("=" * 80)
    logger.info(f"🔍 AGENT MESSAGE DEBUG - {context}")
    logger.info("=" * 80)
    logger.info(f"Role: {role}")
    logger.info(f"Content length: {len(str(content))} chars")
    
    # Check for file_id in content
    if isinstance(content, str):
        # Check for file_id in XML format
        file_id_pattern = r'file_id=["\']([^"\']+)["\']'
        file_ids = re.findall(file_id_pattern, content)
        
        # Also check for file_id in base64 data (might be embedded)
        # Base64 images are huge, so check first 1000 and last 1000 chars
        if len(content) > 2000:
            content_sample = content[:1000] + "..." + content[-1000:]
        else:
            content_sample = content
        
        # Check for file_id patterns in the sample
        file_id_in_sample = re.findall(file_id_pattern, content_sample)
        
        if file_ids:
            logger.info(f"📁 Found file_ids in message: {file_ids}")
        elif file_id_in_sample:
            logger.info(f"📁 Found file_ids in content sample: {file_id_in_sample}")
        else:
            # Check if it's a base64 image (starts with data:image/)
            if content.startswith('data:image/'):
                logger.info("📸 Content is base64 image - file_id might be in metadata")
                # Try to find file_id in the data URL or nearby text
                # Sometimes file_id is mentioned before/after the base64
                logger.info(f"   First 200 chars: {content[:200]}")
            else:
                logger.info("⚠️ No file_id found in message content")
        
        # Check for refusal patterns (only in non-base64 content to avoid false positives)
        if not content.startswith('data:image/'):
            refusal_patterns = [
                r"can't access",
                r"cannot access",
                r"need.*URL",
                r"require.*URL",
                r"public.*URL",
                r"upload.*image",
                r"share.*URL",
            ]
            for pattern in refusal_patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                if matches:
                    logger.warning(f"🚫 REFUSAL DETECTED: Pattern '{pattern}' found in message!")
                    logger.warning(f"   Matches: {matches}")
    
    logger.info("=" * 80)


def log_tool_call(tool_name: str, args: Dict[str, Any], context: str = ""):
    """Log tool calls for debugging"""
    logger.info("=" * 80)
    logger.info(f"🔧 TOOL CALL DEBUG - {context}")
    logger.info("=" * 80)
    logger.info(f"Tool: {tool_name}")
    logger.info(f"Args: {json.dumps(args, indent=2)}")
    
    # Check if reference_images contains file_id
    if 'reference_images' in args:
        ref_images = args['reference_images']
        logger.info(f"📁 reference_images: {ref_images}")
        if ref_images:
            for img in ref_images:
                if isinstance(img, str):
                    is_file_id = not (img.startswith('http://') or 
                                    img.startswith('https://') or 
                                    img.startswith('data:image/'))
                    logger.info(f"   - {img[:50]}... (is_file_id: {is_file_id})")
    
    logger.info("=" * 80)


def detect_refusal_in_response(response: str) -> bool:
    """Detect if agent is refusing to use file_id"""
    refusal_indicators = [
        "can't access",
        "cannot access",
        "need.*URL",
        "require.*URL",
        "public.*URL",
        "upload.*image",
        "share.*URL",
        "file_id.*internal",
        "internal.*reference",
    ]
    
    for pattern in refusal_indicators:
        if re.search(pattern, response, re.IGNORECASE):
            logger.error(f"🚫 REFUSAL DETECTED: '{pattern}' found in response!")
            return True
    
    return False


def log_system_prompt_check(system_prompt: str):
    """Log if system prompt contains file_id instructions"""
    logger.info("=" * 80)
    logger.info("📋 SYSTEM PROMPT CHECK")
    logger.info("=" * 80)
    
    has_file_id_instructions = "file_id" in system_prompt.lower()
    has_critical_rule = "CRITICAL RULE" in system_prompt or "CRITICAL" in system_prompt
    has_mandatory = "MANDATORY" in system_prompt or "MUST" in system_prompt
    
    logger.info(f"Contains file_id instructions: {has_file_id_instructions}")
    logger.info(f"Contains CRITICAL/MANDATORY rules: {has_critical_rule or has_mandatory}")
    
    if not has_file_id_instructions:
        logger.error("❌ System prompt does NOT contain file_id instructions!")
    
    # Show first 500 chars of system prompt
    logger.info(f"System prompt preview (first 500 chars):")
    logger.info(system_prompt[:500])
    logger.info("=" * 80)

