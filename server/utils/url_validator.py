"""
URL Validator for Referral Links
Ensures only legitimate Deriv partner links are accepted for security.

Security measures based on PortSwigger's URL Validation Bypass research:
- URL normalization and decoding before validation
- Strict whitelist approach
- Multiple parser verification
- Defense against SSRF, open redirects, and parsing ambiguities
"""
from urllib.parse import urlparse, parse_qs, unquote, quote
from typing import Tuple
from loguru import logger
import re


class ReferralURLValidator:
    """
    Validates referral URLs to prevent security vulnerabilities:
    - URL injection attacks
    - Phishing attempts
    - Malicious redirects
    """
    
    # Whitelist of allowed domains (most secure approach)
    ALLOWED_DOMAINS = [
        "partners.deriv.com",
    ]
    
    # Allowed URL schemes
    ALLOWED_SCHEMES = ["https"]
    
    # Required path
    REQUIRED_PATH = "/rx"
    
    # Required query parameters (at least one must be present)
    REQUIRED_PARAMS = ["sidc", "sidi"]
    
    @classmethod
    def _normalize_url(cls, url: str) -> str:
        """
        Normalize and decode URL to prevent bypass via encoding tricks.
        
        PortSwigger recommends this to prevent attacks like:
        - Double encoding: %2520 -> %20 -> space
        - Unicode encoding: \u0040 -> @
        - Mixed case domains: PaRtNeRs.DeRiV.cOm
        """
        # Remove leading/trailing whitespace and control characters
        url = url.strip()
        url = ''.join(char for char in url if ord(char) >= 32)
        
        # Decode URL-encoded characters (but only once to avoid double-decode attacks)
        try:
            decoded = unquote(url)
            # If decoding changed the URL, it might be an encoding attack
            if decoded != url:
                logger.warning(f"URL was encoded, decoded from: {url[:50]}... to: {decoded[:50]}...")
            url = decoded
        except Exception:
            pass  # Keep original if decoding fails
        
        # Normalize Unicode characters that could be used for obfuscation
        url = url.encode('ascii', 'ignore').decode('ascii')
        
        return url
    
    @classmethod
    def _check_for_parser_discrepancies(cls, url: str) -> Tuple[bool, str]:
        """
        Check for URL parsing ambiguities that could lead to SSRF.
        
        PortSwigger research shows attackers exploit differences in how
        parsers interpret URLs like:
        - https://expected.com@evil.com (some parsers see @evil.com as auth)
        - https://expected.com#@evil.com (fragment vs netloc confusion)
        - https://expected.com\\@evil.com (backslash interpretation)
        """
        # Check for @ symbol (could indicate user:pass@host or confused parser)
        if '@' in url:
            parsed = urlparse(url)
            # @ is only valid in userinfo (before the actual domain)
            # If @ appears after the scheme://, it's suspicious
            if parsed.netloc and '@' in parsed.netloc:
                # Check if it's before or after the actual domain
                parts = parsed.netloc.split('@')
                if len(parts) > 1:
                    actual_domain = parts[-1].lower()
                    if actual_domain not in cls.ALLOWED_DOMAINS:
                        logger.warning(f"Suspicious @ symbol - actual domain: {actual_domain}")
                        return False, "URL contains suspicious authentication syntax"
        
        # Check for backslashes (Windows-style paths that confuse parsers)
        if '\\' in url:
            logger.warning("Backslash detected in URL")
            return False, "URL contains invalid characters (backslash)"
        
        # Check for rare whitespace characters that some parsers ignore
        for char in url:
            if char in ['\t', '\n', '\r', '\x0b', '\x0c']:
                logger.warning(f"Whitespace character detected: {repr(char)}")
                return False, "URL contains invalid whitespace characters"
        
        # Check for multiple slashes after protocol (////)
        if url.startswith('https://') or url.startswith('http://'):
            after_protocol = url.split('://', 1)[1] if '://' in url else ''
            if after_protocol.startswith('/'):
                logger.warning("Multiple slashes after protocol")
                return False, "Invalid URL format (multiple slashes)"
        
        return True, ""
    
    @classmethod
    def _check_for_ip_address(cls, domain: str) -> bool:
        """
        Check if domain is an IP address (IPv4 or IPv6).
        We only allow domain names, not IPs.
        """
        # Check for IPv4 (simple pattern)
        ipv4_pattern = r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$'
        if re.match(ipv4_pattern, domain):
            return True
        
        # Check for IPv6 (contains colons)
        if ':' in domain:
            return True
        
        # Check for decimal/hex encoded IPs
        if domain.isdigit() or (domain.startswith('0x') and len(domain) > 2):
            return True
        
        return False
    
    @classmethod
    def validate(cls, url: str) -> Tuple[bool, str]:
        """
        Validate referral URL against security rules.
        
        Args:
            url: The referral URL to validate
            
        Returns:
            Tuple of (is_valid, error_message)
            - If valid: (True, "")
            - If invalid: (False, "Descriptive error message")
        """
        if not url or not url.strip():
            return False, "Referral URL is required"
        
        # Step 1: Normalize URL (PortSwigger best practice)
        original_url = url
        url = cls._normalize_url(url)
        
        # Step 2: Check for parser ambiguities (PortSwigger research)
        is_safe, error_msg = cls._check_for_parser_discrepancies(url)
        if not is_safe:
            return False, error_msg
        
        try:
            # Step 3: Parse URL
            parsed = urlparse(url)
            
            # Validate scheme (must be HTTPS)
            if parsed.scheme not in cls.ALLOWED_SCHEMES:
                logger.warning(f"Invalid URL scheme: {parsed.scheme}")
                return False, "Only HTTPS URLs are allowed for security reasons"
            
            # Validate domain (whitelist approach - most secure)
            domain = parsed.netloc.lower()
            
            # Check for IP addresses (not allowed)
            if cls._check_for_ip_address(domain):
                logger.warning(f"IP address not allowed: {domain}")
                return False, "IP addresses are not allowed. Use domain name instead"
            
            # Strip port if present (partners.deriv.com:443 -> partners.deriv.com)
            if ':' in domain:
                domain = domain.split(':')[0]
            
            # Check against whitelist
            if domain not in cls.ALLOWED_DOMAINS:
                logger.warning(f"Invalid domain: {domain}")
                return False, f"Only Deriv partner links are allowed (partners.deriv.com)"
            
            # Validate path
            if parsed.path != cls.REQUIRED_PATH:
                logger.warning(f"Invalid path: {parsed.path}")
                return False, f"Invalid Deriv partner link format. Expected path: {cls.REQUIRED_PATH}"
            
            # Validate query parameters
            query_params = parse_qs(parsed.query)
            
            # Check if at least one required parameter exists
            has_required_param = any(
                param in query_params for param in cls.REQUIRED_PARAMS
            )
            
            if not has_required_param:
                logger.warning(f"Missing required parameters. Found: {list(query_params.keys())}")
                return False, f"Invalid Deriv partner link. Must contain 'sidc' or 'sidi' parameter"
            
            # Additional security checks
            
            # Check for suspicious characters in parameter values
            for param, values in query_params.items():
                for value in values:
                    if len(value) > 500:  # Prevent DoS via extremely long parameters
                        logger.warning(f"Parameter value too long: {param}")
                        return False, "URL parameter values are too long"
                    
                    # Check for null bytes (common injection technique)
                    if '\x00' in value:
                        logger.warning(f"Null byte detected in parameter: {param}")
                        return False, "Invalid characters in URL"
            
            # Prevent fragment injection
            if parsed.fragment:
                logger.warning(f"URL fragment detected: {parsed.fragment}")
                return False, "URL fragments are not allowed"
            
            logger.info(f"Valid referral URL: {parsed.netloc}{parsed.path}")
            return True, ""
            
        except Exception as e:
            logger.error(f"Error validating URL: {e}")
            return False, "Invalid URL format"


def validate_referral_url(url: str) -> Tuple[bool, str]:
    """
    Convenience function to validate referral URL.
    
    Args:
        url: The referral URL to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    return ReferralURLValidator.validate(url)


# Example usage and tests
if __name__ == "__main__":
    # Valid URLs
    valid_urls = [
        "https://partners.deriv.com/rx?sidc=0D733F86-E7ED-4B94-9FF8-75FE0E10C78B&utm_campaign=dynamicworks&utm_medium=affiliate&utm_source=CU99768",
        "https://partners.deriv.com/rx?sidc=760C9761-5EFE-4D82-8F92-DC556B7ABD96&utm_campaign=dynamicworks&utm_medium=affiliate&utm_source=CU99768",
        "https://partners.deriv.com/rx?sidi=9CF899E3-2DC8-441A-95AF-E2C7F5767401&utm_campaign=dynamicworks&utm_medium=affiliate&utm_source=CU99768",
    ]
    
    # Invalid URLs (including PortSwigger attack vectors)
    invalid_urls = [
        "",  # Empty string (required field)
        "   ",  # Whitespace only
        "http://partners.deriv.com/rx?sidc=test",  # HTTP instead of HTTPS
        "https://evil.com/rx?sidc=test",  # Wrong domain
        "https://partners.deriv.com/wrong-path?sidc=test",  # Wrong path
        "https://partners.deriv.com/rx",  # Missing required params
        "https://partners.deriv.com/rx?wrong_param=test",  # Wrong param
        "javascript:alert('xss')",  # XSS attempt
        "https://partners.deriv.com/rx?sidc=test#fragment",  # Fragment not allowed
        
        # PortSwigger bypass attempts
        "https://partners.deriv.com@evil.com/rx?sidc=test",  # @ confusion attack
        "https://partners.deriv.com\\@evil.com/rx?sidc=test",  # Backslash bypass
        "https://partners.deriv.com\t.evil.com/rx?sidc=test",  # Tab character
        "https://192.168.1.1/rx?sidc=test",  # IP address (SSRF)
        "https://2130706433/rx?sidc=test",  # Decimal IP encoding
        "https://0x7f000001/rx?sidc=test",  # Hex IP encoding
        "https:////partners.deriv.com/rx?sidc=test",  # Multiple slashes
        "https://partners.deriv.com%00.evil.com/rx?sidc=test",  # Null byte (after decode)
    ]
    
    print("Testing valid URLs:")
    for url in valid_urls:
        is_valid, error = validate_referral_url(url)
        print(f"  {url[:50]}... -> {is_valid}")
        if not is_valid:
            print(f"    ERROR: {error}")
    
    print("\nTesting invalid URLs:")
    for url in invalid_urls:
        is_valid, error = validate_referral_url(url)
        print(f"  {url[:50]}... -> {is_valid}")
        if not is_valid:
            print(f"    Expected error: {error}")

