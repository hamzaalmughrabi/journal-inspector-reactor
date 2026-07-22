import json
import os

with open("scopus_evaluation_batch_workflow.json", "r", encoding="utf-8") as f:
    data = json.load(f)

nodes = data["nodes"]
connections = data["connections"]

# 1. Add Webhook for Single Author
nodes.append({
  "parameters": {
    "httpMethod": "POST",
    "path": "evaluate-single",
    "options": {}
  },
  "id": "webhook-trigger",
  "name": "Webhook (Single Author)",
  "type": "n8n-nodes-base.webhook",
  "typeVersion": 1.1,
  "position": [ 100, 500 ]
})

# 2. Add Postgres Read for Batch results
nodes.append({
  "parameters": {
    "operation": "executeQuery",
    "query": "SELECT * FROM evaluations WHERE DATE(evaluated_at) = CURRENT_DATE;"
  },
  "id": "postgres-read-node",
  "name": "Read Batch Results",
  "type": "n8n-nodes-base.postgres",
  "typeVersion": 2.2,
  "position": [ 750, -100 ]
})

# 3. Add an IF node to split after processing
nodes.append({
  "parameters": {
    "conditions": {
      "boolean": [
        {
          "value1": "={{ $node['Webhook (Single Author)'].json != null ? false : true }}",
          "value2": True
        }
      ]
    }
  },
  "id": "if-batch-mode",
  "name": "Is Batch Mode?",
  "type": "n8n-nodes-base.if",
  "typeVersion": 1,
  "position": [ 1900, 300 ]
})

# Rearrange Export and Email for Batch
for n in nodes:
    if n["name"] == "Export Excel Report":
        n["position"] = [ 1000, -100 ]
    if n["name"] == "Email Summary":
        n["position"] = [ 1250, -100 ]
    if n["name"] == "AI Agent Claude - Report Generator":
        # Keep its position or adjust slightly
        pass

# Update connections
# Clear old connections for nodes we are modifying
connections["AI Agent Claude - Report Generator"] = {
  "main": [
    [
      { "node": "Save to PostgreSQL", "type": "main", "index": 0 },
      { "node": "Streamlit / Webhook", "type": "main", "index": 0 }
    ]
  ]
}

# Webhook -> APIs
connections["Webhook (Single Author)"] = {
  "main": [
    [
      { "node": "Publications List", "type": "main", "index": 0 },
      { "node": "Author Metrics", "type": "main", "index": 0 },
      { "node": "Co-authors Network", "type": "main", "index": 0 }
    ]
  ]
}

# Split In Batches -> APIs (Index 0 is loop, Index 1 is done for version 3)
connections["Split In Batches"] = {
  "main": [
    [ # loop branch (index 0)
      { "node": "Publications List", "type": "main", "index": 0 },
      { "node": "Author Metrics", "type": "main", "index": 0 },
      { "node": "Co-authors Network", "type": "main", "index": 0 }
    ],
    [ # done branch (index 1)
      { "node": "Read Batch Results", "type": "main", "index": 0 }
    ]
  ]
}

# Read Batch Results -> Export Excel
connections["Read Batch Results"] = {
  "main": [
    [
      { "node": "Export Excel Report", "type": "main", "index": 0 }
    ]
  ]
}

# Export Excel -> Email Summary
connections["Export Excel Report"] = {
  "main": [
    [
      { "node": "Email Summary", "type": "main", "index": 0 }
    ]
  ]
}

# Save to Postgres -> IF node
connections["Save to PostgreSQL"] = {
  "main": [
    [
      { "node": "Is Batch Mode?", "type": "main", "index": 0 }
    ]
  ]
}

# IF node True (Batch) -> Split In Batches (to continue the loop)
# IF node False (Single) -> Export Excel Report (create a single file and email)
connections["Is Batch Mode?"] = {
  "main": [
    [ # True (Batch)
      { "node": "Split In Batches", "type": "main", "index": 0 }
    ],
    [ # False (Single)
      { "node": "Export Excel Report", "type": "main", "index": 0 }
    ]
  ]
}

# Overwrite original
with open("scopus_evaluation_batch_workflow.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)

print("Workflow updated.")
