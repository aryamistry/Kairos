#!/usr/bin/env python3
"""
Fix script to add resources to existing user roadmaps.

This script updates the custom_roadmap field for users who went through
onboarding before resources were properly preserved in the generate_roadmap function.
"""
import asyncio
import json
from copy import deepcopy
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import AsyncSessionLocal
from models import User
from roadmap_data import BASE_ROADMAPS, _ROADMAP_INDEX


async def fix_user_resources():
    """Add resources to existing user custom roadmaps."""
    async with AsyncSessionLocal() as db:
        result = await db.execute(select(User))
        users = result.scalars().all()
        
        fixed_count = 0
        
        for user in users:
            if not user.custom_roadmap:
                print(f"User {user.email} has no custom_roadmap, skipping...")
                continue
            
            custom = user.custom_roadmap
            base_roadmap_id = user.roadmap_id
            
            # Get the base roadmap to copy resources from
            base_rm = _ROADMAP_INDEX.get(base_roadmap_id, BASE_ROADMAPS[0])
            
            # Build a map of topic names to resources from base roadmap
            resource_map = {}
            for city in base_rm["cities"]:
                for topic in city["topics"]:
                    # Use topic name as key (case-insensitive)
                    key = topic["name"].lower().strip()
                    if "resources" in topic and topic["resources"]:
                        resource_map[key] = deepcopy(topic["resources"])
            
            # Update custom roadmap cities/topics with resources
            updated = False
            for city in custom.get("cities", []):
                for topic in city.get("topics", []):
                    # Check if topic already has resources
                    if "resources" in topic and topic["resources"]:
                        continue
                    
                    # Try to find matching resources by topic name
                    topic_name = topic.get("name", "").lower().strip()
                    
                    # Try exact match first
                    if topic_name in resource_map:
                        topic["resources"] = deepcopy(resource_map[topic_name])
                        updated = True
                        print(f"  ✓ Added resources to: {topic['name']}")
                        continue
                    
                    # Try partial match (in case of modified descriptions)
                    for base_name, resources in resource_map.items():
                        # Check if the base topic name is in the custom topic name
                        # or vice versa (handles cases like "React Basics — Advanced")
                        if base_name in topic_name or topic_name in base_name:
                            topic["resources"] = deepcopy(resources)
                            updated = True
                            print(f"  ✓ Added resources to: {topic['name']} (matched: {base_name})")
                            break
            
            if updated:
                # Save the updated custom_roadmap back to the database
                # IMPORTANT: SQLAlchemy doesn't detect in-place JSON modifications
                # We need to reassign the column to trigger the update
                user.custom_roadmap = custom
                # Mark the attribute as modified explicitly
                from sqlalchemy.orm.attributes import flag_modified
                flag_modified(user, "custom_roadmap")
                await db.commit()
                fixed_count += 1
                print(f"✅ Fixed roadmap for user: {user.name} ({user.email})")
            else:
                print(f"ℹ️  No updates needed for user: {user.name} ({user.email})")
        
        print(f"\n{'='*60}")
        print(f"Summary: Fixed {fixed_count} user roadmap(s)")
        print(f"{'='*60}")


if __name__ == "__main__":
    print("KAIROS Resource Fix Script")
    print("="*60)
    print("This script adds missing resources to existing user roadmaps.")
    print("="*60)
    print()
    
    asyncio.run(fix_user_resources())
    
    print()
    print("Done! Users will now see resources on their city pages.")
    print("Restart the server if it's currently running.")
