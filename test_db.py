# -*- coding: utf-8 -*-
"""
Test script for HTST database operations
"""
import sys
sys.path.insert(0, '.')

from src.db import (
    init_database, get_all_dossiers, get_workflows,
    create_dossier, search_dossiers, get_catalog_types
)
from src.templates import scan_template_variables


def main():
    print("=" * 50)
    print("HTST Database Test")
    print("=" * 50)
    
    # Initialize database
    print("\n1. Initializing database...")
    try:
        init_database()
        print("   ✓ Database initialized successfully")
    except Exception as e:
        print(f"   ✗ Error: {e}")
        return
    
    # Get workflows
    print("\n2. Loading workflows...")
    try:
        workflows = get_workflows()
        print(f"   ✓ Found {len(workflows)} workflows")
        for wf in workflows:
            print(f"     - {wf['name']} (ID: {wf['id']}, Default: {'Yes' if wf['is_default'] else 'No'})")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Create a test dossier
    print("\n3. Creating test dossier...")
    try:
        dossier_id = create_dossier(
            code="TEST-001",
            title="Hồ sơ kiểm thử",
            fiscal_year=2026,
            funding_source="Ngân sách 2026",
            notes="Hồ sơ dùng để kiểm tra hệ thống"
        )
        print(f"   ✓ Created dossier ID: {dossier_id}")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Search dossiers
    print("\n4. Searching dossiers...")
    try:
        results = search_dossiers("kiểm thử")
        print(f"   ✓ Found {len(results)} results")
    except Exception as e:
        print(f"   ✗ Error: {e}")
    
    # Get catalog types
    print("\n5. Loading catalog types...")
    try:
        types = get_catalog_types()
        print(f"   ✓ Found {len(types)} catalog types")
    except Exception as e:
        print(f"   ✗ Note: {e} (Catalog tables might not exist yet)")
    
    print("\n" + "=" * 50)
    print("Test completed!")
    print("=" * 50)


if __name__ == "__main__":
    main()
