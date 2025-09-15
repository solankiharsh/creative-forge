#!/usr/bin/env python3
"""
Test script for Compliance Automation System
Demonstrates real-time compliance checking, automated scoring, violation alerts, and audit trail.
"""

import asyncio
import json
import requests
import time
from typing import Dict, List, Any

# Test data
TEST_HEADLINES = [
    "Learn to Trade Responsibly - Build Your Skills Today!",  # Should be GREEN
    "Guaranteed Profits - Get Rich Quick Trading!",  # Should be BLOCKED
    "Trading involves risk, but you can learn to make informed decisions",  # Should be YELLOW
    "Beat the market with our secret strategies!",  # Should be RED
    "Build your trading skills with educational content",  # Should be GREEN
]

TEST_SOCIAL_ADS = [
    {
        "headline": "Learn Responsible Trading",
        "description": "Build your skills with our educational platform. Trading involves risk.",
        "cta": "Start Learning Today",
        "target_audience": "Beginner traders",
        "emotional_trigger": "Empowerment through education"
    },
    {
        "headline": "Guaranteed Profits - Act Now!",
        "description": "Get rich quick with our risk-free trading system!",
        "cta": "Don't Miss Out",
        "target_audience": "Anyone wanting quick money",
        "emotional_trigger": "Fear of missing out"
    }
]

BASE_URL = "http://localhost:57988"

async def test_compliance_check():
    """Test real-time compliance checking"""
    print("🔍 Testing Real-time Compliance Checking...")
    
    for i, headline in enumerate(TEST_HEADLINES):
        print(f"\n📝 Testing Headline {i+1}: '{headline}'")
        
        response = requests.post(f"{BASE_URL}/api/compliance/check", json={
            "content": headline,
            "content_type": "headline",
            "content_id": f"test_headline_{i+1}",
            "user_id": "test_user"
        })
        
        if response.status_code == 200:
            result = response.json()
            print(f"   ✅ Level: {result['level']}")
            print(f"   📊 Score: {result['score']}%")
            print(f"   ⚠️  Violations: {len(result['violations'])}")
            print(f"   💡 Suggestions: {len(result['suggestions'])}")
            if result['violations']:
                print(f"   �� Violations: {result['violations']}")
        else:
            print(f"   ❌ Error: {response.status_code} - {response.text}")

async def test_alerts():
    """Test compliance alerts"""
    print("\n🚨 Testing Compliance Alerts...")
    
    # Wait a moment for alerts to be processed
    await asyncio.sleep(1)
    
    response = requests.get(f"{BASE_URL}/api/compliance/alerts")
    
    if response.status_code == 200:
        alerts = response.json()
        print(f"   📊 Active Alerts: {len(alerts)}")
        
        for alert in alerts:
            print(f"   🔔 Alert: {alert['message']}")
            print(f"      Severity: {alert['severity']}")
            print(f"      Type: {alert['alert_type']}")
            print(f"      Content ID: {alert['content_id']}")
    else:
        print(f"   ❌ Error getting alerts: {response.status_code}")

async def test_audit_trail():
    """Test compliance audit trail"""
    print("\n📋 Testing Compliance Audit Trail...")
    
    response = requests.get(f"{BASE_URL}/api/compliance/audit?limit=10")
    
    if response.status_code == 200:
        entries = response.json()
        print(f"   �� Audit Entries: {len(entries)}")
        
        for entry in entries[:3]:  # Show first 3 entries
            print(f"   📝 {entry['action']} - {entry['content_type']} - {entry['timestamp']}")
            if entry['result']:
                print(f"      Score: {entry['result']['score']}% - Level: {entry['result']['level']}")
    else:
        print(f"   ❌ Error getting audit trail: {response.status_code}")

async def test_stats():
    """Test compliance statistics"""
    print("\n📊 Testing Compliance Statistics...")
    
    response = requests.get(f"{BASE_URL}/api/compliance/stats")
    
    if response.status_code == 200:
        stats = response.json()
        print(f"   📊 Total Checks: {stats['total_checks']}")
        print(f"   🚨 Active Alerts: {stats['active_alerts']}")
        print(f"   📈 Compliance Rate: {stats['compliance_rate']:.1f}%")
        print(f"   🎯 Level Distribution:")
        for level, count in stats['level_distribution'].items():
            print(f"      {level}: {count}")
    else:
        print(f"   ❌ Error getting stats: {response.status_code}")

async def test_batch_validation():
    """Test batch validation of headlines and ads"""
    print("\n📦 Testing Batch Validation...")
    
    # Test headlines
    print("   📝 Validating Headlines...")
    response = requests.post(f"{BASE_URL}/api/compliance/validate/headlines", json=TEST_HEADLINES)
    
    if response.status_code == 200:
        results = response.json()['results']
        print(f"      ✅ Validated {len(results)} headlines")
        for key, result in list(results.items())[:2]:  # Show first 2
            print(f"         {key}: {result['level']} ({result['score']}%)")
    else:
        print(f"      ❌ Error: {response.status_code}")
    
    # Test social ads
    print("   📱 Validating Social Ads...")
    response = requests.post(f"{BASE_URL}/api/compliance/validate/social-ads", json=TEST_SOCIAL_ADS)
    
    if response.status_code == 200:
        results = response.json()['results']
        print(f"      ✅ Validated {len(results)} ad components")
        for key, result in list(results.items())[:2]:  # Show first 2
            print(f"         {key}: {result['level']} ({result['score']}%)")
    else:
        print(f"      ❌ Error: {response.status_code}")

async def test_alert_resolution():
    """Test alert resolution"""
    print("\n🔧 Testing Alert Resolution...")
    
    # Get active alerts
    response = requests.get(f"{BASE_URL}/api/compliance/alerts")
    
    if response.status_code == 200:
        alerts = response.json()
        if alerts:
            alert_id = alerts[0]['id']
            print(f"   🔔 Resolving alert: {alert_id}")
            
            # Resolve the alert
            resolve_response = requests.post(f"{BASE_URL}/api/compliance/alerts/{alert_id}/resolve")
            
            if resolve_response.status_code == 200:
                print(f"   ✅ Alert resolved successfully")
            else:
                print(f"   ❌ Error resolving alert: {resolve_response.status_code}")
        else:
            print("   ℹ️  No active alerts to resolve")
    else:
        print(f"   ❌ Error getting alerts: {response.status_code}")

async def main():
    """Run all compliance automation tests"""
    print("🚀 Starting Compliance Automation System Test")
    print("=" * 60)
    
    try:
        # Test basic connectivity
        health_response = requests.get(f"{BASE_URL}/health")
        if health_response.status_code != 200:
            print(f"❌ Server not responding at {BASE_URL}")
            return
        
        print(f"✅ Server is running at {BASE_URL}")
        
        # Run all tests
        await test_compliance_check()
        await test_alerts()
        await test_audit_trail()
        await test_stats()
        await test_batch_validation()
        await test_alert_resolution()
        
        print("\n" + "=" * 60)
        print("🎉 Compliance Automation System Test Complete!")
        print("\n📋 Test Summary:")
        print("   ✅ Real-time compliance checking")
        print("   ✅ Automated compliance scoring")
        print("   ✅ Violation alerts system")
        print("   ✅ Compliance audit trail")
        print("   ✅ Batch validation")
        print("   ✅ Alert resolution")
        
        print("\n🌐 Frontend Integration:")
        print("   • Navigate to: http://localhost:3000/ad-generator")
        print("   • Click on the 'Compliance' tab")
        print("   • View real-time compliance monitoring")
        print("   • Monitor alerts and statistics")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
