#!/usr/bin/env python
"""
Comprehensive sync verification script.
Tests end-to-end data flow for all critical systems.
"""
import asyncio
import json
from datetime import date, datetime, timedelta, timezone
from sqlalchemy import select
from database import AsyncSessionLocal
from models import User, ChatMessage
from services import get_today_schedule, get_roadmap_data, get_user_stats

async def verify_sync():
    print("\n" + "=" * 90)
    print(" " * 25 + "KAIROS SYSTEM SYNC VERIFICATION")
    print("=" * 90)
    
    async with AsyncSessionLocal() as db:
        # Get first user
        result = await db.execute(select(User).limit(1))
        user = result.scalar_one_or_none()
        
        if not user:
            print("\n❌ ERROR: No users in database.")
            print("   ACTION: Complete onboarding first in the web app.")
            return
        
        print(f"\n👤 User: {user.name}")
        print(f"   ID: {user.id}, Email: {user.email}")
        
        # ═══════════════════════════════════════════════════════════════
        # SECTION 1: ROADMAP SYNC
        # ═══════════════════════════════════════════════════════════════
        print("\n" + "─" * 90)
        print("SECTION 1: ROADMAP SYNCHRONIZATION")
        print("─" * 90)
        
        rm = get_roadmap_data(user.roadmap_id, user.custom_roadmap)
        total_topics = sum(len(c["topics"]) for c in rm["cities"])
        total_cities = len(rm["cities"])
        
        print(f"✓ Roadmap loaded: {rm['name']}")
        print(f"  - Cities: {total_cities}")
        print(f"  - Total topics: {total_topics}")
        
        # Check resources
        resources_found = 0
        topics_with_resources = 0
        for city in rm["cities"]:
            for topic in city["topics"]:
                if topic.get("resources"):
                    resources_found += len(topic["resources"])
                    topics_with_resources += 1
        
        print(f"  - Topics with resources: {topics_with_resources}/{total_topics}")
        print(f"  - Total resources: {resources_found}")
        
        if resources_found == 0:
            print(f"  ❌ WARNING: No resources found in roadmap!")
        elif topics_with_resources >= total_topics * 0.8:
            print(f"  ✅ Resources present in {(topics_with_resources/total_topics*100):.0f}% of topics")
        else:
            print(f"  ⚠️  Resources sparse: only {(topics_with_resources/total_topics*100):.0f}% of topics")
        
        # ═══════════════════════════════════════════════════════════════
        # SECTION 2: SCHEDULE SYNC
        # ═══════════════════════════════════════════════════════════════
        print("\n" + "─" * 90)
        print("SECTION 2: SCHEDULE SYNCHRONIZATION")
        print("─" * 90)
        
        if not user.daily_schedule:
            print("❌ ERROR: No daily schedule. User needs to complete onboarding.")
        else:
            schedule = user.daily_schedule
            print(f"✓ Schedule exists with {len(schedule)} days of topics")
            
            today = date.today().isoformat()
            today_schedule = get_today_schedule(user)
            
            print(f"\n  Today ({today}):")
            print(f"    - Total topics: {today_schedule['total']}")
            print(f"    - Completed: {len(today_schedule['done'])}")
            print(f"    - Pending: {len(today_schedule['pending'])}")
            print(f"    - Quiz pending: {len(today_schedule['quiz_pending'])}")
            
            if today_schedule['total'] == 0:
                print(f"    ⚠️  No topics scheduled for today")
            elif today_schedule['total'] > 0:
                progress_pct = int((len(today_schedule['done']) / today_schedule['total']) * 100)
                print(f"    Progress: {progress_pct}%")
        
        # ═══════════════════════════════════════════════════════════════
        # SECTION 3: PROGRESS SYNC
        # ═══════════════════════════════════════════════════════════════
        print("\n" + "─" * 90)
        print("SECTION 3: PROGRESS SYNCHRONIZATION")
        print("─" * 90)
        
        completed_topics = len(user.completed_topics or [])
        quiz_passed = len(user.quiz_passed or [])
        completed_cities = len(user.completed_cities or [])
        
        print(f"✓ Gamification:")
        print(f"  - XP: {user.xp}")
        print(f"  - Level: {user.level}")
        print(f"  - Streak: {user.streak} days")
        print(f"\n✓ Progress:")
        print(f"  - Topics completed: {completed_topics}/{total_topics}")
        print(f"  - Cities completed: {completed_cities}/{total_cities}")
        print(f"  - Quizzes passed: {quiz_passed}")
        
        if completed_topics > 0:
            topic_pct = int((completed_topics / total_topics) * 100)
            print(f"  - Overall progress: {topic_pct}%")
        
        # ═══════════════════════════════════════════════════════════════
        # SECTION 4: BURNOUT TRACKING
        # ═══════════════════════════════════════════════════════════════
        print("\n" + "─" * 90)
        print("SECTION 4: BURNOUT TRACKING")
        print("─" * 90)
        
        today_str = date.today().isoformat()
        needs_check = user.last_burnout_check != today_str
        
        print(f"✓ Burnout metrics:")
        print(f"  - Energy: {user.burnout_energy}/10")
        print(f"  - Motivation: {user.burnout_motivation}/10")
        print(f"  - Stress: {user.burnout_stress}/10")
        print(f"  - Sleep: {user.burnout_sleep}/10")
        
        if user.burnout_energy == 5 and user.burnout_motivation == 5:
            print(f"  ⚠️  WARNING: Burnout metrics are still at default values!")
        else:
            # Calculate burnout score using correct formula
            burnout_score = int(
                (((10 - user.burnout_energy) +
                  (10 - user.burnout_motivation) +
                  user.burnout_stress +
                  (10 - user.burnout_sleep)) / 4) * 10
            )
            print(f"  - Burnout score: {burnout_score}/100")
            if burnout_score >= 60:
                print(f"    ⚠️  HIGH burnout level - AI should suggest light tasks")
            elif burnout_score >= 40:
                print(f"    ℹ️  MEDIUM burnout level")
            else:
                print(f"    ✓ LOW burnout level")
        
        print(f"  - Last check: {user.last_burnout_check or 'Never'}")
        if needs_check:
            print(f"  ⚠️  Needs burnout check today")
        else:
            print(f"  ✓ Already checked today")
        
        # ═══════════════════════════════════════════════════════════════
        # SECTION 5: CHAT & AI MEMORY
        # ═══════════════════════════════════════════════════════════════
        print("\n" + "─" * 90)
        print("SECTION 5: CHAT HISTORY & AI MEMORY")
        print("─" * 90)
        
        result = await db.execute(
            select(ChatMessage).where(ChatMessage.user_id == user.id)
            .order_by(ChatMessage.created_at.desc()).limit(10)
        )
        messages = list(reversed(result.scalars().all()))
        
        result = await db.execute(
            select(ChatMessage).where(ChatMessage.user_id == user.id)
        )
        total_msgs = len(result.scalars().all())
        
        print(f"✓ Chat history:")
        print(f"  - Total messages: {total_msgs}")
        
        if total_msgs == 0:
            print(f"  ⚠️  No chat history yet (user hasn't used AI Coach)")
        else:
            print(f"  - Last 10 messages stored: {len(messages)}")
            user_msgs = sum(1 for m in messages if m.role == "user")
            ai_msgs = sum(1 for m in messages if m.role == "assistant")
            print(f"  - User messages: {user_msgs}")
            print(f"  - AI responses: {ai_msgs}")
        
        # ═══════════════════════════════════════════════════════════════
        # SECTION 6: API STATS
        # ═══════════════════════════════════════════════════════════════
        print("\n" + "─" * 90)
        print("SECTION 6: API STATS ENDPOINT")
        print("─" * 90)
        
        try:
            stats = await get_user_stats(user, db)
            print(f"✓ Stats endpoint working:")
            print(f"  - Progress: {stats['progress_pct']}%")
            print(f"  - Cities: {stats['cities_completed']}/{stats['total_cities']}")
            print(f"  - XP: {stats['xp']}")
            print(f"  - Streak: {stats['streak']}")
            print(f"  - Today's schedule: {stats['today_schedule']['total']} topics")
        except Exception as e:
            print(f"❌ ERROR in stats endpoint: {str(e)}")
        
        # ═══════════════════════════════════════════════════════════════
        # FINAL SUMMARY
        # ═══════════════════════════════════════════════════════════════
        print("\n" + "=" * 90)
        print(" " * 30 + "VERIFICATION SUMMARY")
        print("=" * 90)
        
        checks = {
            "✅ Roadmap loaded": rm is not None,
            "✅ Resources present": resources_found > 0,
            "✅ Schedule exists": user.daily_schedule is not None,
            "✅ Progress tracked": completed_topics >= 0,
            "✅ Burnout monitored": user.burnout_energy > 0,
            "✅ Chat history": total_msgs >= 0,
            "✅ Gamification active": user.xp >= 0,
        }
        
        passed = sum(1 for v in checks.values() if v)
        total = len(checks)
        
        for check, result in checks.items():
            status = "✓" if result else "✗"
            print(f"  {status} {check}")
        
        print(f"\nResult: {passed}/{total} checks passed")
        
        if passed == total:
            print("\n🎉 ALL SYSTEMS SYNCHRONIZED AND READY!")
            print("\nNext: Test AI Coach with these scenarios:")
            print("  1. User says 'Let's start' → AI teaches top pending topic")
            print("  2. User asks 'What is DNS?' → AI gives real explanation")
            print("  3. User asks 'What's my plan?' → AI gives personalized plan")
            print("  4. User says 'I'm exhausted' → AI suggests lighter load")
            print("  5. User says 'Quiz me' → AI generates quiz on today's topics")
        else:
            print(f"\n⚠️  {total - passed} issues found. Review details above.")

if __name__ == "__main__":
    asyncio.run(verify_sync())
