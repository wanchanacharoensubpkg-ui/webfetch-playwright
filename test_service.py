#!/usr/bin/env python3
"""
Test script for the Web Content Fetcher API
"""

import requests
import json
import sys

def test_get_endpoint():
    """Test the GET /fetch endpoint"""
    print("Testing GET /fetch endpoint...")
    
    # Test with a simple URL
    test_url = "https://httpbin.org/html"
    
    try:
        response = requests.get(f"http://localhost:8000/fetch", params={
            "url": test_url,
            "wait_time": 5,
            "return_format": "text"
        })
        
        if response.status_code == 200:
            print(f"✓ GET request successful! Response length: {len(response.text)} characters")
            print(f"✓ First 100 characters: {response.text[:100]}...")
        else:
            print(f"✗ GET request failed with status {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ GET request failed with exception: {e}")
        return False
    
    # Test JSON format
    try:
        response = requests.get(f"http://localhost:8000/fetch", params={
            "url": test_url,
            "wait_time": 5,
            "return_format": "json"
        })
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ JSON GET request successful! URL: {data['url']}, Content length: {data['content_length']}")
        else:
            print(f"✗ JSON GET request failed with status {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ JSON GET request failed with exception: {e}")
        return False
    
    return True

def test_post_endpoint():
    """Test the POST /fetch endpoint"""
    print("\nTesting POST /fetch endpoint...")
    
    test_url = "https://httpbin.org/html"
    
    try:
        response = requests.post("http://localhost:8000/fetch", json={
            "url": test_url,
            "wait_time": 5,
            "return_format": "json"
        })
        
        if response.status_code == 200:
            data = response.json()
            print(f"✓ POST request successful! URL: {data['url']}, Content length: {data['content_length']}")
        else:
            print(f"✗ POST request failed with status {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ POST request failed with exception: {e}")
        return False
    
    return True

def test_error_handling():
    """Test error handling"""
    print("\nTesting error handling...")
    
    # Test invalid URL
    try:
        response = requests.get("http://localhost:8000/fetch", params={
            "url": "not-a-valid-url",
            "wait_time": 5
        })
        
        if response.status_code == 400:
            print("✓ Invalid URL correctly rejected with 400 status")
        else:
            print(f"✗ Invalid URL should return 400, got {response.status_code}: {response.text}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ Error handling test failed with exception: {e}")
        return False
    
    return True

def test_root_endpoint():
    """Test the root endpoint"""
    print("\nTesting root endpoint...")
    
    try:
        response = requests.get("http://localhost:8000/")
        
        if response.status_code == 200:
            print(f"✓ Root endpoint working: {response.text.strip()}")
        else:
            print(f"✗ Root endpoint failed with status {response.status_code}")
            return False
            
    except requests.exceptions.RequestException as e:
        print(f"✗ Root endpoint test failed with exception: {e}")
        return False
    
    return True

def main():
    """Run all tests"""
    print("Web Content Fetcher API - Test Suite")
    print("=" * 50)
    
    # Check if service is running
    try:
        requests.get("http://localhost:8000/")
    except requests.exceptions.ConnectionError:
        print("✗ Service is not running on http://localhost:8000")
        print("Please start the service with: python main.py")
        sys.exit(1)
    
    all_tests_passed = True
    
    all_tests_passed &= test_root_endpoint()
    all_tests_passed &= test_get_endpoint()
    all_tests_passed &= test_post_endpoint()
    all_tests_passed &= test_error_handling()
    
    print("\n" + "=" * 50)
    if all_tests_passed:
        print("✓ All tests passed!")
        return 0
    else:
        print("✗ Some tests failed!")
        return 1

if __name__ == "__main__":
    sys.exit(main())