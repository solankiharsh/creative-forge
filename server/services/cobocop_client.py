"""
Cobocop API client for compliance checking of generated images.
"""

import requests
import base64
from pathlib import Path
from typing import Dict, Any, Optional
from loguru import logger


class CobocopClient:
    """Client for Cobocop compliance checking API."""
    
    def __init__(self, base_url: str = "https://capi-staging.deriv.ai"):
        self.base_url = base_url
        self.api_endpoint = f"{base_url}/api/v1/cobocop/compliance-check/image"
        
    def check_image_compliance(
        self, 
        image_path: str, 
        guidelines: str = "internal_marketing"
    ) -> Dict[str, Any]:
        """
        Check image compliance using Cobocop API.
        
        Args:
            image_path: Path to the image file
            guidelines: Type of guidelines ('affiliates' or 'internal_marketing')
            
        Returns:
            Dictionary with compliance results
        """
        if not Path(image_path).exists():
            raise FileNotFoundError(f"Image file not found: {image_path}")
            
        if guidelines not in ["affiliates", "internal_marketing"]:
            raise ValueError(f"Invalid guidelines: {guidelines}. Must be 'affiliates' or 'internal_marketing'")
        
        try:
            logger.info(f"Checking compliance for image: {Path(image_path).name}")
            logger.info(f"Using guidelines: {guidelines}")

            with open(image_path, "rb") as image_file:
                files = {
                    "file": (Path(image_path).name, image_file, "image/png")
                }
                data = {"guidelines": guidelines}

                response = requests.post(
                    self.api_endpoint,
                    files=files,
                    data=data,
                    timeout=60
                )
                response.raise_for_status()

                payload = response.json()
                logger.debug(f"Cobocop raw response: {payload}")

                if isinstance(payload, list):
                    if not payload:
                        raise ValueError("Cobocop API returned an empty response list")
                    payload = payload[0]

                if not isinstance(payload, dict):
                    raise ValueError("Cobocop API returned unexpected response format")

                if "status" not in payload:
                    raise ValueError("Cobocop API response missing 'status' field")

                result = {
                    "status": payload.get("status"),
                    "category": payload.get("category"),
                    "evidence": payload.get("evidence"),
                    "severity": payload.get("severity"),
                    "recommendation": payload.get("recommendation"),
                    "raw_response": payload
                }

                logger.info(f"Cobocop status: {result['status']}")
                return result

        except requests.exceptions.Timeout as exc:
            logger.error("Cobocop API request timed out")
            raise RuntimeError("Cobocop API request timed out") from exc
        except requests.exceptions.RequestException as exc:
            logger.error(f"Cobocop API request failed: {exc}")
            raise RuntimeError(f"Cobocop API request failed: {exc}") from exc
        except Exception:
            logger.exception("Cobocop compliance check failed")
            raise
    
    def check_image_base64_compliance(
        self, 
        image_base64: str, 
        guidelines: str = "internal_marketing"
    ) -> Dict[str, Any]:
        """
        Check image compliance using base64 image data.
        
        Args:
            image_base64: Base64 encoded image data
            guidelines: Type of guidelines ('affiliates' or 'internal_marketing')
            
        Returns:
            Dictionary with compliance results
        """
        if guidelines not in ["affiliates", "internal_marketing"]:
            raise ValueError(f"Invalid guidelines: {guidelines}. Must be 'affiliates' or 'internal_marketing'")
        
        try:
            logger.info("Checking compliance for base64 image")
            logger.info(f"Using guidelines: {guidelines}")

            # Decode base64 to bytes
            image_data = base64.b64decode(image_base64)
            
            # Create a temporary file-like object
            files = {
                "file": ("image.png", image_data, "image/png")
            }
            data = {"guidelines": guidelines}

            response = requests.post(
                self.api_endpoint,
                files=files,
                data=data,
                timeout=60
            )
            response.raise_for_status()

            payload = response.json()
            logger.debug(f"Cobocop raw response: {payload}")

            if isinstance(payload, list):
                if not payload:
                    raise ValueError("Cobocop API returned an empty response list")
                payload = payload[0]

            if not isinstance(payload, dict):
                raise ValueError("Cobocop API returned unexpected response format")

            if "status" not in payload:
                raise ValueError("Cobocop API response missing 'status' field")

            result = {
                "status": payload.get("status"),
                "category": payload.get("category"),
                "evidence": payload.get("evidence"),
                "severity": payload.get("severity"),
                "recommendation": payload.get("recommendation"),
                "raw_response": payload
            }

            logger.info(f"Cobocop status: {result['status']}")
            return result

        except requests.exceptions.Timeout as exc:
            logger.error("Cobocop API request timed out")
            raise RuntimeError("Cobocop API request timed out") from exc
        except requests.exceptions.RequestException as exc:
            logger.error(f"Cobocop API request failed: {exc}")
            raise RuntimeError(f"Cobocop API request failed: {exc}") from exc
        except Exception:
            logger.exception("Cobocop compliance check failed")
            raise
    
    def check_multiple_images(
        self, 
        image_paths: list, 
        guidelines: str = "internal_marketing"
    ) -> Dict[str, Any]:
        """
        Check compliance for multiple images.
        
        Args:
            image_paths: List of image file paths
            guidelines: Type of guidelines to use
            
        Returns:
            Dictionary with results for each image
        """
        results = {}
        
        for i, image_path in enumerate(image_paths, 1):
            logger.info(f"Checking image {i}/{len(image_paths)}: {Path(image_path).name}")
            results[image_path] = self.check_image_compliance(image_path, guidelines)
            
        return results


def test_cobocop_api():
    """Test function to verify Cobocop API integration."""
    client = CobocopClient()
    
    # Test with a sample image from our generated images
    sample_images = [
        "/Users/anikethdanam/Desktop/ad-generator/generated_images/campaign_image_01_metaphorical.png",
        "/Users/anikethdanam/Desktop/ad-generator/generated_images/campaign_image_02_metaphorical.png"
    ]
    
    logger.info("Starting Cobocop API smoke test")

    for image_path in sample_images:
        if not Path(image_path).exists():
            logger.warning(f"Image not found: {image_path}")
            continue

        try:
            result = client.check_image_compliance(image_path, "internal_marketing")
            logger.info(
                "Image %s compliance status: %s",
                Path(image_path).name,
                result.get("status"),
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Cobocop test failed for %s: %s", Path(image_path).name, exc)


if __name__ == "__main__":
    test_cobocop_api()
