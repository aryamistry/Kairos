#!/usr/bin/env python
"""Test script to diagnose Gemini API connectivity."""
import asyncio
import sys
import traceback
from config import get_settings
from services import _call_gemini, _call_gemini_chat, _get_gemini_keys

async def main():
    print("=" * 80)
    print("KAIROS GEMINI API DIAGNOSTIC")
    print("=" * 80)
    
    settings = get_settings()
    
    # Step 1: Check if API keys are loaded
    print("\n1. API Key Configuration:")
    print(f"   GEMINI_API_KEY set: {bool(settings.GEMINI_API_KEY)}")
    print(f"   GEMINI_API_KEY_2 set: {bool(settings.GEMINI_API_KEY_2)}")
    print(f"   GEMINI_API_KEY_3 set: {bool(settings.GEMINI_API_KEY_3)}")
    print(f"   Model: {settings.GEMINI_MODEL}")
    
    keys = _get_gemini_keys()
    print(f"\n   Total keys available: {len(keys)}")
    if not keys:
        print("   ❌ ERROR: No API keys configured!")
        return
    
    # Step 2: Test simple Gemini call
    print("\n2. Testing Simple Gemini Call:")
    try:
        response = await _call_gemini("Say 'KAIROS API is working' and nothing else.", expect_json=False)
        if response:
            print(f"   ✅ SUCCESS: {response}")
        else:
            print("   ❌ No response from Gemini (all keys failed)")
    except Exception as e:
        print(f"   ❌ EXCEPTION: {str(e)}")
        traceback.print_exc()
    
    # Step 3: Test chat-style call
    print("\n3. Testing Gemini Chat Call (Multi-turn):")
    try:
        contents = [
            {"role": "user", "parts": [{"text": "You are a test assistant. Respond with exactly 'KAIROS Chat API is working'."}]}
        ]
        response = await _call_gemini_chat(contents)
        if response:
            print(f"   ✅ SUCCESS: {response}")
        else:
            print("   ❌ No response from Gemini chat (all keys failed)")
    except Exception as e:
        print(f"   ❌ EXCEPTION: {str(e)}")
        traceback.print_exc()
    
    # Step 4: Test JSON response
    print("\n4. Testing Gemini JSON Response:")
    try:
        prompt = 'Return this JSON: {"status": "ok", "message": "KAIROS JSON API working"}'
        response = await _call_gemini(prompt, expect_json=True)
        if response:
            print(f"   ✅ SUCCESS: {response}")
        else:
            print("   ❌ No JSON response from Gemini")
    except Exception as e:
        print(f"   ❌ EXCEPTION: {str(e)}")
        traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("Diagnostic Complete")
    print("=" * 80)

if __name__ == "__main__":
    asyncio.run(main())
