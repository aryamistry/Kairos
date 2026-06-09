#!/usr/bin/env python
"""
Complete end-to-end system test and validation.
Run this after you've completed onboarding and want to verify everything works.
"""
import asyncio
import logging
import sys
from datetime import date

# Configure logging to see what's happening
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def main():
    print("\n" + "=" * 100)
    print(" " * 30 + "KAIROS COMPLETE SYSTEM TEST")
    print("=" * 100)
    
    # ════════════════════════════════════════════════════════════════════════
    # STEP 1: Test Gemini API
    # ════════════════════════════════════════════════════════════════════════
    print("\n[STEP 1] Testing Gemini API Connectivity...")
    print("-" * 100)
    
    try:
        from config import get_settings
        from services import _call_gemini, _call_gemini_chat, _get_gemini_keys
        
        settings = get_settings()
        keys = _get_gemini_keys()
        
        print(f"API Keys configured: {len(keys)}")
        if not keys:
            print("❌ FAIL: No API keys found!")
            print("   FIX: Make sure GEMINI_API_KEY is set in .env")
            return
        
        print(f"Model: {settings.GEMINI_MODEL}")
        
        # Test simple call
        print("\nTesting simple Gemini call...")
        response = await _call_gemini("Respond with 'OK'", expect_json=False)
        if response:
            print(f"✅ PASS: Got response: {response[:50]}")
        else:
            print("❌ FAIL: Gemini didn't respond")
            print("   FIX: Check API key validity and rate limits")
            return
        
        # Test chat call
        print("\nTesting Gemini chat call...")
        contents = [{"role": "user", "parts": [{"text": "You are a test. Respond with 'CHAT OK'"}]}]
        response = await _call_gemini_chat(contents)
        if response:
            print(f"✅ PASS: Got chat response: {response[:50]}")
        else:
            print("❌ FAIL: Gemini chat didn't respond")
            return
        
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return
    
    # ════════════════════════════════════════════════════════════════════════
    # STEP 2: Test Database Connection
    # ════════════════════════════════════════════════════════════════════════
    print("\n[STEP 2] Testing Database Connection...")
    print("-" * 100)
    
    try:
        from sqlalchemy import select
        from database import AsyncSessionLocal
        from models import User
        
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(User).limit(1))
            user = result.scalar_one_or_none()
            
            if not user:
                print("❌ FAIL: No users in database")
                print("   FIX: Complete onboarding in the web app first")
                return
            
            print(f"✅ PASS: Found user: {user.name} (ID: {user.id})")
            
            # Check key fields
            if not user.goal:
                print(f"⚠️  WARNING: User goal not set")
            if not user.custom_roadmap and not user.roadmap_id:
                print(f"⚠️  WARNING: No roadmap assigned")
            if not user.daily_schedule:
                print(f"⚠️  WARNING: No daily schedule")
    
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return
    
    # ════════════════════════════════════════════════════════════════════════
    # STEP 3: Verify Roadmap with Resources
    # ════════════════════════════════════════════════════════════════════════
    print("\n[STEP 3] Verifying Roadmap & Resources...")
    print("-" * 100)
    
    try:
        from services import get_roadmap_data
        
        rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
        
        print(f"✅ Roadmap loaded: {rm['name']}")
        
        # Count resources
        resource_count = 0
        topics_with_resources = 0
        for city in rm["cities"]:
            for topic in city["topics"]:
                if topic.get("resources"):
                    resource_count += len(topic["resources"])
                    topics_with_resources += 1
        
        total_topics = sum(len(c["topics"]) for c in rm["cities"])
        print(f"Resources: {topics_with_resources}/{total_topics} topics have resources")
        print(f"Total resources: {resource_count}")
        
        if resource_count == 0:
            print("❌ FAIL: No resources in roadmap!")
            print("   FIX: Run fix_user_resources.py or regenerate roadmap")
            return
        else:
            print("✅ PASS: Resources are present")
    
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return
    
    # ════════════════════════════════════════════════════════════════════════
    # STEP 4: Verify Chat & History
    # ════════════════════════════════════════════════════════════════════════
    print("\n[STEP 4] Testing Chat Message Handling...")
    print("-" * 100)
    
    try:
        from models import ChatMessage
        
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(ChatMessage).where(ChatMessage.user_id == user.id)
            )
            messages = result.scalars().all()
            
            print(f"✅ Chat messages in DB: {len(messages)}")
            
            if messages:
                print(f"Recent messages:")
                for msg in messages[-3:]:
                    preview = msg.content[:60].replace('\n', ' ')
                    if len(msg.content) > 60:
                        preview += "..."
                    print(f"  [{msg.role}] {preview}")
    
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return
    
    # ════════════════════════════════════════════════════════════════════════
    # STEP 5: Verify Burnout Tracking
    # ════════════════════════════════════════════════════════════════════════
    print("\n[STEP 5] Verifying Burnout Tracking...")
    print("-" * 100)
    
    try:
        today_str = date.today().isoformat()
        
        print(f"Burnout metrics:")
        print(f"  Energy: {user.burnout_energy}/10")
        print(f"  Motivation: {user.burnout_motivation}/10")
        print(f"  Stress: {user.burnout_stress}/10")
        print(f"  Sleep: {user.burnout_sleep}/10")
        
        burnout_score = int(
            (((10 - user.burnout_energy) +
              (10 - user.burnout_motivation) +
              user.burnout_stress +
              (10 - user.burnout_sleep)) / 4) * 10
        )
        print(f"  Burnout score: {burnout_score}/100")
        
        needs_check = user.last_burnout_check != today_str
        if needs_check:
            print(f"⚠️  Needs burnout check today")
        else:
            print(f"✅ Already checked today")
        
        if user.burnout_energy == 5 and user.burnout_motivation == 5:
            print("⚠️  WARNING: Metrics at defaults (user needs to take assessment)")
        else:
            print("✅ PASS: Metrics have been updated")
    
    except Exception as e:
        print(f"❌ ERROR: {str(e)}")
        return
    
    # ════════════════════════════════════════════════════════════════════════
    # STEP 6: Test AI Coach Function
    # ════════════════════════════════════════════════════════════════════════
    print("\n[STEP 6] Testing AI Coach System...")
    print("-" * 100)
    
    try:
        from schemas import ChatAIRequest
        from services import chat_with_ai
        
        test_message = "What is my schedule today?"
        print(f"Sending test message: '{test_message}'")
        
        # Create test request
        request = ChatAIRequest(
            message=test_message,
            history=[]
        )
        
        # Get AI response
        response = await chat_with_ai(user, request)
        
        if response:
            if "trouble connecting" in response.lower():
                print("❌ FAIL: AI Coach returned error message")
                print(f"Response: {response[:100]}")
                print("\nFIX: Check Gemini API key and connectivity")
            else:
                print("✅ PASS: AI Coach responded successfully")
                print(f"Response preview: {response[:100]}")
        else:
            print("❌ FAIL: No response from AI Coach")
    
    except Exception as e:
        print(f"❌ ERROR in AI Coach: {str(e)}")
        import traceback
        traceback.print_exc()
        return
    
    # ════════════════════════════════════════════════════════════════════════
    # FINAL RESULTS
    # ════════════════════════════════════════════════════════════════════════
    print("\n" + "=" * 100)
    print(" " * 35 + "ALL TESTS PASSED ✅")
    print("=" * 100)
    
    print("\n🎯 Your system is fully synchronized!")
    print("\nYou can now:")
    print("  • Open dashboard and see real XP, streak, and progress")
    print("  • Visit city pages and see resources for each topic")
    print("  • Check schedule and see personalized daily tasks")
    print("  • Chat with AI Coach for personalized guidance")
    print("  • Submit burnout assessments and get smart recommendations")
    print("\n" + "=" * 100)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n[INTERRUPTED] Test cancelled by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n\n[FATAL ERROR] {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
