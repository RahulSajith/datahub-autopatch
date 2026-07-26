# 🤖 DataHub AutoPatch Agent

&gt; **Hackathon:** Build with DataHub: The Agent Hackathon  
&gt; **Category:** Agents That Do Real Work  
&gt; **YC Request:** Self-Maintaining APIs

## 🎯 Problem

Data pipelines break silently when upstream APIs change their schemas. A field rename like `list_price` → `unit_price` can crash production ETL jobs, corrupt dashboards, and trigger 3 AM pages.

**Current state:** Engineers manually discover breakages after failures occur.

## 💡 Solution

**DataHub AutoPatch** is an AI agent that:

1. **Monitors** DataHub metadata for schema changes in upstream sources
2. **Detects** breaking changes (field renames, removals, type changes)
3. **Reads** downstream pipeline code that depends on the changed schema
4. **Generates** patched code using the new field names
5. **Outputs** a git diff for human review before merging

## 🏗️ Architecture
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  DataHub        │────▶│  AutoPatch      │────▶│  Patched Code   │
│  (Schema +      │     │  Agent          │     │  + Git Diff     │
│   Lineage)      │     │  (GraphQL +     │     │                 │
│                 │     │   Rule-based    │     │                 │
│                 │     │   LLM)          │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
│
▼
┌─────────────────┐
│  Upstream API   │
│  list_price     │
│  unit_price     │  ← BREAKING CHANGE
└─────────────────┘

## 📁 Files

| File | Description |
|---|---|
| `pipeline.py` | Original data pipeline (uses `list_price`) |
| `autopatch_agent.py` | The agent that detects drift and patches code |
| `pipeline_patched.py` | Auto-generated patched pipeline (uses `unit_price`) |
| `schema_patch.diff` | Git diff showing the proposed changes |

## 🚀 How It Works

### 1. Fetch Live Schema from DataHub
```python
schema = fetch_schema_from_datahub(PRODUCTS_URN)
# Returns 12 fields including 'list_price'
2. Detect Schema Drift
old_fields = {'list_price', 'product_id', ...}
new_fields = {'unit_price', 'product_id', ...}
# Detected: list_price -> unit_price
3. Generate Patch
patched_code = old_code.replace('list_price', 'unit_price')
# Updates code, comments, and sample data
4. Output Git Diff
-    revenue = df['list_price'] * df['quantity']
+    revenue = df['unit_price'] * df['quantity']
🛠️ Tech Stack
DataHub — Open-source metadata platform (local instance)
GraphQL — Live schema queries from DataHub
Python — Agent logic and code patching
Git — Version control and diff generation
🏃 Quick Start
# 1. Start DataHub locally
datahub docker quickstart

# 2. Load sample data
datahub datapack load showcase-ecommerce

# 3. Run the agent
python autopatch_agent.py

# 4. Review the diff
cat schema_patch.diff
📊 Demo Scenario
| Step | Action                                           | Result                  |
| ---- | ------------------------------------------------ | ----------------------- |
| 1    | DataHub loads `PRODUCTS` table with `list_price` | ✅ Schema cataloged      |
| 2    | Upstream API renames `list_price` → `unit_price` | 🚨 Breaking change      |
| 3    | Agent queries DataHub, detects drift             | 🔍 `list_price` missing |
| 4    | Agent patches `pipeline.py`                      | 🛠️ Code updated        |
| 5    | Git diff generated for review                    | 📋 Ready to merge       |
🔮 Future Enhancements
[ ] Integrate with real LLM (OpenAI/GPT-4) for complex code generation
[ ] Support multiple file patching (dbt models, Airflow DAGs)
[ ] Automated PR creation via GitHub API
[ ] Slack/Email alerts for schema drift
[ ] Multi-field rename detection

