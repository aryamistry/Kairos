#!/usr/bin/env python
"""Diagnostic script to check database state and data synchronization."""
import asyncio
import json
from datetime import date
from sqlalchemy import select
from database import AsyncSessionLocal
from models import User, ChatMessage

async def check_db_sync():
    print("\n" + "=" * 80)
    print("KAIROS DATABASE & SYNC DIAGNOSTIC")
    print("=" * 80)
    
    async with AsyncSessionLocal() as db:
        # Get first user
        result = await db.execute(select(User).limit(1))
        user = result.scalar_one_or_none()
        
        if not user:
            print("\n❌ No users in database. Run onboarding first.")
            return
        
        print(f"\n📊 USER: {user.name} (ID: {user.id})")
        print(f"   Email: {user.email}")
        print(f"   Goal: {user.goal or 'Not set'}")
        print(f"   Study time: {user.study_time}h/day")
        print(f"   Energy level: {user.energy_level}/10")
        
        # XP & Gamification
        print(f"\n🎮 GAMIFICATION:")
        print(f"   XP: {user.xp}")
        print(f"   Level: {user.level}")
        print(f"   Streak: {user.streak} days")
        
        # Roadmap
        print(f"\n🗺️  ROADMAP:")
        print(f"   Roadmap ID: {user.roadmap_id}")
        print(f"   Current city: {user.current_city_id}")
        print(f"   Completed cities: {user.completed_cities or []}")
        print(f"   Total completed topics: {len(user.completed_topics or [])}")
        print(f"   Quiz passed: {len(user.quiz_passed or [])}")
        
        # Custom roadmap check
        if user.custom_roadmap:
            cities = user.custom_roadmap.get("cities", [])
            print(f"   Custom roadmap: YES ({len(cities)} cities)")
            if cities:
                first_city = cities[0]
                topics = first_city.get("topics", [])
                print(f"     - First city: {first_city.get('name')} ({len(topics)} topics)")
                if topics:
                    first_topic = topics[0]
                    resources = first_topic.get("resources", [])
                    print(f"       - First topic: {first_topic.get('name')}")
                    print(f"       - Resources: {len(resources)} found")
                    if resources:
                        print(f"         ✅ Resources DO exist in custom roadmap!")
                        for i, r in enumerate(resources[:2], 1):
                            print(f"            {i}. {r.get('label', 'N/A')}")
                    else:
                        print(f"         ❌ No resources in first topic of custom roadmap")
        else:
            print(f"   Custom roadmap: NO (using built-in)")
        
        # Schedule
        print(f"\n📅 SCHEDULE:")
        if user.daily_schedule:
            sched = user.daily_schedule
            print(f"   Days with schedule: {len(sched)}")
            today_str = date.today().isoformat()
            today_topics = sched.get(today_str, [])
            print(f"   Today's topics: {len(today_topics)}")
            if today_topics:
                print(f"     - Topics: {today_topics}")
        else:
            print(f"   Schedule: NOT SET (needs onboarding)")
        
        # Burnout tracking
        print(f"\n😓 BURNOUT TRACKING:")
        print(f"   Last check: {user.last_burnout_check or 'Never'}")
        print(f"   Energy: {user.burnout_energy}/10")
        print(f"   Motivation: {user.burnout_motivation}/10")
        print(f"   Stress: {user.burnout_stress}/10")
        print(f"   Sleep: {user.burnout_sleep}/10")
        
        today = date.today().isoformat()
        needs_check = user.last_burnout_check != today
        print(f"   Needs check today: {'YES' if needs_check else 'NO'}")
        
        # Chat history
        print(f"\n💬 CHAT HISTORY:")
        result = await db.execute(
            select(ChatMessage)
            .where(ChatMessage.user_id == user.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(5)
        )
        messages = list(reversed(result.scalars().all()))
        print(f"   Total messages: (counting...)")
        result = await db.execute(
            select(ChatMessage).where(ChatMessage.user_id == user.id)
        )
        total_msgs = len(result.scalars().all())
        print(f"   Total messages: {total_msgs}")
        if messages:
            print(f"   Last 5 messages:")
            for msg in messages:
                preview = msg.content[:60].replace('\n', ' ') + ('...' if len(msg.content) > 60 else '')
                print(f"     - [{msg.role.upper()}] {preview}")
        
        # Connection test summary
        print(f"\n✅ DATABASE: CONNECTED")
        print(f"   User data: {'✅ COMPLETE' if user.goal else '❌ INCOMPLETE (needs onboarding)'}")
        print(f"   Roadmap: {'✅ LOADED' if user.custom_roadmap or user.roadmap_id else '❌ NOT SET'}")
        print(f"   Schedule: {'✅ ACTIVE' if user.daily_schedule else '❌ NEEDS ONBOARDING'}")
        print(f"   Burnout: {'✅ TRACKED' if user.last_burnout_check else '❌ NEEDS FIRST CHECK'}")
        print(f"   Chat: {'✅ LOGGING' if total_msgs > 0 else '⚠️  NO HISTORY YET'}")

if __name__ == "__main__":
    asyncio.run(check_db_sync())
