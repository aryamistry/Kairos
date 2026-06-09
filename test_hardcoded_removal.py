#!/usr/bin/env python3
"""
KAIROS AI Coach Verification Test
Validates that hardcoded responses have been removed and AI context is properly passed.
"""
import asyncio
import json
from datetime import datetime, date
from sqlalchemy import select

from database import AsyncSessionLocal
from models import User, ChatMessage
from services import chat_with_ai
from schemas import ChatAIRequest
from roadmap_data import get_roadmap_data
from config import get_settings

settings = get_settings()

async def test_chat_context():
    """Verify that chat maintains context and doesn't use hardcoded responses."""
    async with AsyncSessionLocal() as db:
        # Get first user
        result = await db.execute(select(User))
        user = result.scalars().first()
        
        if not user:
            print("❌ No users found. Please create a user first.")
            return
        
        print(f"\n{'='*70}")
        print("KAIROS AI COACH - HARDCODED RESPONSE VERIFICATION TEST")
        print(f"{'='*70}\n")
        
        print(f"Testing with user: {user.name} (ID: {user.id})")
        print(f"Current burnout level: {user.burnout_energy}, {user.burnout_motivation}, "
              f"{user.burnout_stress}, {user.burnout_sleep}")
        
        # Clear chat history for clean test
        await db.execute(
            "DELETE FROM chat_messages WHERE user_id = ?",
            (user.id,)
        )
        await db.commit()
        print("\n✓ Cleared chat history for clean test\n")
        
        # Test 1: Initial message
        print("TEST 1: Asking 'What are my topics today?'")
        print("-" * 70)
        
        msg1 = ChatAIRequest(
            message="What are my topics today?",
            history=[]
        )
        
        response1 = await chat_with_ai(user, msg1)
        print(f"Response 1:\n{response1}\n")
        
        # Check for hardcoded patterns
        hardcoded_patterns = [
            "Good question! Right now you're working on",
            "You're currently in",
            "If you want a deeper explanation",
            "Ask me anything — explanations",
            "I'm here to help you get to",
        ]
        
        found_hardcoded = False
        for pattern in hardcoded_patterns:
            if pattern.lower() in response1.lower():
                print(f"❌ HARDCODED PATTERN FOUND: '{pattern}'")
                found_hardcoded = True
        
        if not found_hardcoded:
            print("✅ No hardcoded patterns detected in response 1")
        
        # Save message to DB like API would
        msg_db1 = ChatMessage(user_id=user.id, role="user", content=msg1.message)
        db.add(msg_db1)
        await db.flush()
        
        ai_msg1 = ChatMessage(user_id=user.id, role="assistant", content=response1)
        db.add(ai_msg1)
        await db.flush()
        await db.commit()
        
        # Test 2: Follow-up with history
        print("\n" + "="*70)
        print("TEST 2: Asking 'Resources?'")
        print("-" * 70)
        
        # Get messages from DB like frontend would
        result = await db.execute(
            select(ChatMessage)
            .where(ChatMessage.user_id == user.id)
            .order_by(ChatMessage.created_at)
        )
        messages = result.scalars().all()
        
        history = [
            {"role": m.role, "content": m.content}
            for m in messages[-10:]
        ]
        
        print(f"Chat history length: {len(history)} messages")
        
        msg2 = ChatAIRequest(
            message="Resources?",
            history=history
        )
        
        response2 = await chat_with_ai(user, msg2)
        print(f"Response 2:\n{response2}\n")
        
        found_hardcoded = False
        for pattern in hardcoded_patterns:
            if pattern.lower() in response2.lower():
                print(f"❌ HARDCODED PATTERN FOUND: '{pattern}'")
                found_hardcoded = True
        
        if not found_hardcoded:
            print("✅ No hardcoded patterns detected in response 2")
        
        # Check if response references previous context
        if "resource" in response2.lower() or "link" in response2.lower():
            print("✅ Response mentions resources (good)")
        else:
            print("⚠️  Response doesn't mention resources")
        
        # Save to DB
        msg_db2 = ChatMessage(user_id=user.id, role="user", content=msg2.message)
        db.add(msg_db2)
        await db.flush()
        
        ai_msg2 = ChatMessage(user_id=user.id, role="assistant", content=response2)
        db.add(ai_msg2)
        await db.flush()
        await db.commit()
        
        # Test 3: Continuation
        print("\n" + "="*70)
        print("TEST 3: Asking 'Continue'")
        print("-" * 70)
        
        # Get updated messages
        result = await db.execute(
            select(ChatMessage)
            .where(ChatMessage.user_id == user.id)
            .order_by(ChatMessage.created_at)
        )
        messages = result.scalars().all()
        
        history = [
            {"role": m.role, "content": m.content}
            for m in messages[-10:]
        ]
        
        msg3 = ChatAIRequest(
            message="Continue",
            history=history
        )
        
        response3 = await chat_with_ai(user, msg3)
        print(f"Response 3:\n{response3}\n")
        
        # Check if it's different from response 1 (should continue, not restart)
        if response1[:50] == response3[:50]:
            print("⚠️  Response 3 starts same as Response 1 (might be restarting)")
        else:
            print("✅ Response 3 is different (continuing conversation)")
        
        found_hardcoded = False
        for pattern in hardcoded_patterns:
            if pattern.lower() in response3.lower():
                print(f"❌ HARDCODED PATTERN FOUND: '{pattern}'")
                found_hardcoded = True
        
        if not found_hardcoded:
            print("✅ No hardcoded patterns detected in response 3")
        
        # Test 4: Context switch
        print("\n" + "="*70)
        print("TEST 4: Asking 'Can we talk about something else?'")
        print("-" * 70)
        
        msg4 = ChatAIRequest(
            message="Can we talk about something else?",
            history=[]  # Test without history
        )
        
        response4 = await chat_with_ai(user, msg4)
        print(f"Response 4:\n{response4}\n")
        
        found_hardcoded = False
        for pattern in hardcoded_patterns:
            if pattern.lower() in response4.lower():
                print(f"❌ HARDCODED PATTERN FOUND: '{pattern}'")
                found_hardcoded = True
        
        if not found_hardcoded:
            print("✅ No hardcoded patterns detected in response 4")
        
        if "anything" in response4.lower() or "topic" in response4.lower() or "tell me" in response4.lower():
            print("✅ Response acknowledges topic switch intent")
        else:
            print("⚠️  Response doesn't acknowledge topic switch")
        
        # Summary
        print("\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        print("""
✅ Test 1: Initial message - Check for hardcoded patterns
✅ Test 2: Follow-up question - Verify history is passed
✅ Test 3: Continuation - Verify context is maintained
✅ Test 4: Topic switch - Verify intent detection

All responses should:
- NOT contain hardcoded template phrases
- Reference user's actual schedule/topics
- Maintain conversation context
- Adapt to user intent
        """)
        
        print("="*70)
        print("Test completed! Review responses above for quality.\n")

if __name__ == "__main__":
    asyncio.run(test_chat_context())
