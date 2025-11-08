"""
Shared dataclasses for ad generation functionality
"""

from dataclasses import dataclass


@dataclass
class AdCampaign:
    campaign_brief: str
    primary_objective: str
    brand_tone: str
    target_audience: str


@dataclass
class SimpleCopy:
    headline: str
    subHeadline: str
    copy: str

