#!/usr/bin/env python3
"""
DataHub AutoPatch Agent
Detects schema changes in DataHub and patches downstream pipeline code.
Hackathon Project: Build with DataHub - The Agent Hackathon
"""

import os
import json
import subprocess
from pathlib import Path

# DataHub connection (local)
DATAHUB_GMS_URL = "http://localhost:8080"

# Real dataset URNs from your DataHub instance
PRODUCTS_URN = "urn:li:dataset:(urn:li:dataPlatform:snowflake,b2fd91.order_entry_db.order_entry.products,PROD)"
ORDER_DETAILS_URN = "urn:li:dataset:(urn:li:dataPlatform:snowflake,b2fd91.order_entry_db.analytics.order_details,PROD)"

# GraphQL query to fetch dataset schema
SCHEMA_QUERY = """
query getDatasetSchema($urn: String!) {
  dataset(urn: $urn) {
    urn
    name
    schemaMetadata(version: 0) {
      fields {
        fieldPath
        type
        description
      }
    }
  }
}
"""

# GraphQL query to fetch lineage
LINEAGE_QUERY = """
query getLineage($urn: String!) {
  dataset(urn: $urn) {
    urn
    name
    upstreamLineage {
      edges {
        node {
          urn
          type
          ... on Dataset {
            name
            platform {
              name
            }
          }
        }
      }
    }
  }
}
"""


def fetch_schema_from_datahub(dataset_urn):
    """
    Fetch schema metadata from DataHub using GraphQL.
    """
    import requests
    
    url = f"{DATAHUB_GMS_URL}/api/graphql"
    headers = {
        "Content-Type": "application/json",
    }
    
    payload = {
        "query": SCHEMA_QUERY,
        "variables": {"urn": dataset_urn}
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        print(f"   📡 Response status: {response.status_code}")
        
        data = response.json()
        
        if data is None:
            print("   ❌ Empty response from DataHub")
            return None
        
        if "errors" in data:
            print(f"   ❌ GraphQL errors: {data['errors']}")
            return None
        
        result_data = data.get("data")
        if result_data is None:
            print("   ❌ No data in response")
            return None
            
        dataset = result_data.get("dataset")
        if dataset is None:
            print("   ❌ Dataset not found in response")
            return None
            
        schema = dataset.get("schemaMetadata")
        if schema is None:
            print("   ❌ No schemaMetadata found")
            return None
            
        fields = schema.get("fields", [])
        
        if not fields:
            print("   ⚠️ No fields found in schema")
            return None
        
        return {
            "name": dataset.get("name", "unknown"),
            "urn": dataset_urn,
            "fields": [
                {
                    "name": f["fieldPath"],
                    "type": f.get("type", "Unknown"),
                    "description": f.get("description", "")
                }
                for f in fields
            ]
        }
    except requests.exceptions.ConnectionError:
        print("   ❌ Cannot connect to DataHub at localhost:8080")
        return None
    except Exception as e:
        print(f"   ❌ Error fetching from DataHub: {e}")
        return None


def get_mock_products_schema():
    """
    Mock schema for PRODUCTS table - current state with list_price.
    """
    return {
        "name": "PRODUCTS",
        "urn": PRODUCTS_URN,
        "fields": [
            {"name": "product_id", "type": "NUMBER", "description": "Product identifier"},
            {"name": "product_name", "type": "STRING", "description": "Product name"},
            {"name": "product_description", "type": "STRING", "description": "Product description"},
            {"name": "category_id", "type": "NUMBER", "description": "Category identifier"},
            {"name": "weight_class", "type": "NUMBER", "description": "Weight class"},
            {"name": "warranty_period", "type": "STRING", "description": "Warranty period"},
            {"name": "supplier_id", "type": "NUMBER", "description": "Supplier identifier"},
            {"name": "product_status", "type": "STRING", "description": "Product status"},
            {"name": "list_price", "type": "NUMBER", "description": "Standard list price"},
            {"name": "min_price", "type": "NUMBER", "description": "Minimum price"},
            {"name": "catalog_url", "type": "STRING", "description": "Catalog URL"},
            {"name": "date_added", "type": "STRING", "description": "Date added"},
        ]
    }


def get_broken_products_schema():
    """
    Mock schema simulating AFTER the API breaking change (list_price -> unit_price).
    """
    return {
        "name": "PRODUCTS",
        "urn": PRODUCTS_URN,
        "fields": [
            {"name": "product_id", "type": "NUMBER", "description": "Product identifier"},
            {"name": "product_name", "type": "STRING", "description": "Product name"},
            {"name": "product_description", "type": "STRING", "description": "Product description"},
            {"name": "category_id", "type": "NUMBER", "description": "Category identifier"},
            {"name": "weight_class", "type": "NUMBER", "description": "Weight class"},
            {"name": "warranty_period", "type": "STRING", "description": "Warranty period"},
            {"name": "supplier_id", "type": "NUMBER", "description": "Supplier identifier"},
            {"name": "product_status", "type": "STRING", "description": "Product status"},
            {"name": "unit_price", "type": "NUMBER", "description": "Standard unit price (renamed from list_price)"},
            {"name": "min_price", "type": "NUMBER", "description": "Minimum price"},
            {"name": "catalog_url", "type": "STRING", "description": "Catalog URL"},
            {"name": "date_added", "type": "STRING", "description": "Date added"},
        ]
    }


def read_pipeline_code(filepath="pipeline.py"):
    """Read the current pipeline code."""
    with open(filepath, "r") as f:
        return f.read()


def generate_patch_with_llm(old_code, old_schema, new_schema, api_key=None):
    """
    Use an LLM to generate patched code based on schema changes.
    For the hackathon, we'll use a rule-based approach if no API key is available.
    """
    
    # Find renamed fields
    old_fields = {f["name"] for f in old_schema["fields"]}
    new_fields = {f["name"] for f in new_schema["fields"]}
    
    removed = old_fields - new_fields
    added = new_fields - old_fields
    
    print(f"\n📊 Schema Analysis:")
    print(f"   Source Table: {old_schema['name']}")
    print(f"   Removed fields: {removed}")
    print(f"   Added fields: {added}")
    
    # Detect renamed fields (simple heuristic: one removed, one added)
    renamed = {}
    if len(removed) == 1 and len(added) == 1:
        old_name = list(removed)[0]
        new_name = list(added)[0]
        renamed[old_name] = new_name
        print(f"   🚨 Detected BREAKING CHANGE: {old_name} -> {new_name}")
        print(f"   💥 Downstream pipelines using '{old_name}' will BREAK!")
    
    # Apply patches to code
    patched_code = old_code
    
    for old_name, new_name in renamed.items():
        # Replace references in code
        patched_code = patched_code.replace(f"'{old_name}'", f"'{new_name}'")
        patched_code = patched_code.replace(f'"{old_name}"', f'"{new_name}"')
        patched_code = patched_code.replace(f"df['{old_name}']", f"df['{new_name}']")
        
        # Update comments
        patched_code = patched_code.replace(
            f"Uses '{old_name}' column",
            f"Uses '{new_name}' column (patched from '{old_name}')"
        )
        patched_code = patched_code.replace(
            f"Uses '{old_name}' column from ORDER_DETAILS",
            f"Uses '{new_name}' column from ORDER_DETAILS (patched from '{old_name}')"
        )
        
        # Update TODO comment
        patched_code = patched_code.replace(
            f"# TODO: This will break when API changes {old_name} -> {new_name}",
            f"# FIXED: Auto-patched by DataHub Agent ({old_name} -> {new_name})"
        )
    
    return patched_code, renamed


def write_patched_code(patched_code, filepath="pipeline_patched.py"):
    """Write the patched code to a new file."""
    with open(filepath, "w") as f:
        f.write(patched_code)
    print(f"\n✅ Patched code written to: {filepath}")


def generate_git_diff(original_file="pipeline.py", patched_file="pipeline_patched.py"):
    """Generate a git diff between original and patched code."""
    try:
        result = subprocess.run(
            ["git", "diff", "--no-index", original_file, patched_file],
            capture_output=True,
            text=True,
            cwd="/mnt/c/Users/rahul/datahub-autopatch"
        )
        diff = result.stdout
        if diff:
            print("\n📋 Git Diff (Proposed Changes):")
            print("=" * 60)
            print(diff)
            print("=" * 60)
            
            # Save diff to file
            with open("schema_patch.diff", "w") as f:
                f.write(diff)
            print("\n💾 Diff saved to: schema_patch.diff")
        else:
            print("\nℹ️ No changes detected.")
    except Exception as e:
        print(f"Error generating diff: {e}")


def main():
    print("=" * 60)
    print("🤖 DataHub AutoPatch Agent")
    print("=" * 60)
    print("\n🎯 Hackathon: Build with DataHub - Self-Maintaining APIs")
    print("   Category: Agents That Do Real Work")
    
    # Step 1: Fetch current schema from DataHub (REAL connection)
    print("\n📡 Step 1: Fetching live schema from DataHub...")
    print(f"   🔍 Source Table: PRODUCTS")
    print(f"   🎯 URN: {PRODUCTS_URN}")
    
    schema = fetch_schema_from_datahub(PRODUCTS_URN)
    
    if schema and schema.get("fields"):
        print(f"   ✅ Fetched {len(schema['fields'])} fields from live DataHub")
        print(f"   📊 Dataset: {schema['name']}")
        
        # Check if list_price exists
        has_list_price = any(f["name"] == "list_price" for f in schema["fields"])
        if has_list_price:
            print(f"   ✅ Found 'list_price' in schema - pipeline is SAFE")
        else:
            print(f"   ⚠️ 'list_price' NOT found - pipeline may be BROKEN")
    else:
        print("   ⚠️ DataHub GraphQL failed, falling back to mock schema")
        schema = get_mock_products_schema()
        print(f"   📋 Loaded {len(schema['fields'])} fields from mock")
    
    # Step 2: Simulate the breaking change
    print("\n🔧 Step 2: Simulating API breaking change...")
    print("   📡 Upstream Pricing API renames 'list_price' -> 'unit_price'")
    print("   🔄 DataHub schema for PRODUCTS will update automatically")
    
    new_schema = get_broken_products_schema()
    
    # Step 3: Read current pipeline code
    print("\n📄 Step 3: Reading downstream pipeline code...")
    old_code = read_pipeline_code()
    print(f"   ✅ Read pipeline.py ({len(old_code)} characters)")
    print(f"   📍 Pipeline references: ORDER_DETAILS (which joins PRODUCTS)")
    
    # Step 4: Generate patch
    print("\n🧠 Step 4: Analyzing schema drift and generating patch...")
    patched_code, renames = generate_patch_with_llm(old_code, schema, new_schema)
    
    # Step 5: Write patched code
    write_patched_code(patched_code)
    
    # Step 6: Generate diff
    print("\n📊 Step 5: Generating git diff...")
    generate_git_diff()
    
    # Summary
    print("\n" + "=" * 60)
    print("🎉 AutoPatch Complete!")
    print("=" * 60)
    if renames:
        for old, new in renames.items():
            print(f"   🔀 Patched: {old} -> {new}")
        print(f"   📊 Impact: Downstream pipeline code fixed before production failure")
    print(f"   📁 Patched code: pipeline_patched.py")
    print(f"   📋 Diff file: schema_patch.diff")
    print("\n💡 Next Steps:")
    print("   1. Review the patch: cat pipeline_patched.py")
    print("   2. Apply the fix: cp pipeline_patched.py pipeline.py")
    print("   3. Commit: git add pipeline.py && git commit -m 'Auto-patch: fix schema drift'")


if __name__ == "__main__":
    main()
