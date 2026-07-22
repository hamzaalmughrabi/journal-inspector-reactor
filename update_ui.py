import json
import os

# --- Update HTML ---
html_path = 'static/author-search.html'
with open(html_path, 'r', encoding='utf-8') as f:
    content = f.read()

batch_button_html = """                <div class="flex items-center gap-4">
                    <button onclick="triggerBatch()" id="btn-batch" class="bg-primary text-white px-6 py-4 rounded-2xl shadow-xl shadow-primary/20 hover:bg-secondary transition-all font-bold text-sm flex items-center gap-2">
                        <span class="material-symbols-outlined">dataset</span>
                        Run Batch Evaluation
                    </button>
                    <div class="relative group">
                        <input type="text" id="authorId" placeholder="Enter Researcher Name or Scopus ID..." """

content = content.replace("""                <div class="flex items-center gap-4">
                    <div class="relative group">
                        <input type="text" id="authorId" placeholder="Enter Researcher Name or Scopus ID..." """, batch_button_html)

email_button_html = """                            <div class="pt-4 border-t border-primary/5 flex flex-wrap justify-center md:justify-start gap-4 items-center">
                                <div class="bg-slate-100 px-4 py-2 rounded-xl text-[10px] font-black text-primary/50 uppercase tracking-widest flex items-center gap-2">
                                    <span class="material-symbols-outlined text-sm">id_card</span> <span id="orcid-badge">ORCID: 0000-0000</span>
                                </div>
                                <button onclick="triggerSingleEmail()" id="btn-single-email" class="bg-secondary/10 text-secondary px-4 py-2 rounded-xl font-bold text-[10px] uppercase tracking-widest hover:bg-secondary hover:text-white transition-all flex items-center gap-2 border border-secondary/20">
                                    <span class="material-symbols-outlined text-sm">mark_email_read</span>
                                    Email AI Report
                                </button>
                            </div>"""

content = content.replace("""                            <div class="pt-4 border-t border-primary/5 flex flex-wrap justify-center md:justify-start gap-4">
                                <div class="bg-slate-100 px-4 py-2 rounded-xl text-[10px] font-black text-primary/50 uppercase tracking-widest flex items-center gap-2">
                                    <span class="material-symbols-outlined text-sm">id_card</span> <span id="orcid-badge">ORCID: 0000-0000</span>
                                </div>
                            </div>""", email_button_html)

js_logic = """        let currentAuthorId = null;
        let currentAuthorName = null;

        function triggerSingleEmail() {
            if (!currentAuthorId) return;
            const btn = document.getElementById('btn-single-email');
            const originalText = btn.innerHTML;
            btn.innerHTML = '<span class="material-symbols-outlined text-sm animate-spin">sync</span> Sending...';
            btn.disabled = true;

            fetch('http://100.58.194.97:5678/webhook-test/6f697889-ae18-4485-8ecb-62478e84aef6', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    scopus_id: currentAuthorId,
                    name: currentAuthorName || 'Unknown'
                })
            }).then(r => {
                btn.innerHTML = '<span class="material-symbols-outlined text-sm">check_circle</span> Sent!';
                setTimeout(() => { btn.innerHTML = originalText; btn.disabled = false; }, 3000);
            }).catch(e => {
                alert('Error sending email request');
                btn.innerHTML = originalText;
                btn.disabled = false;
            });
        }

        function triggerBatch() {
            const btn = document.getElementById('btn-batch');
            const originalText = btn.innerHTML;
            btn.innerHTML = '<span class="material-symbols-outlined animate-spin">sync</span> Triggering...';
            btn.disabled = true;

            fetch('http://100.58.194.97:5678/webhook-test/evaluate-batch', {
                method: 'POST'
            }).then(r => {
                btn.innerHTML = '<span class="material-symbols-outlined">check_circle</span> Batch Started';
                setTimeout(() => { btn.innerHTML = originalText; btn.disabled = false; }, 3000);
            }).catch(e => {
                alert('Error starting batch');
                btn.innerHTML = originalText;
                btn.disabled = false;
            });
        }

        function renderAuthorUI"""

content = content.replace("        function renderAuthorUI", js_logic)

state_logic = """        function renderAuthorUI(data) {
            currentAuthorId = document.getElementById('authorId').value.trim() || data.id;
            currentAuthorName = data.name;
            const m = data.metrics;"""

content = content.replace("""        function renderAuthorUI(data) {
            const m = data.metrics;""", state_logic)

with open(html_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Updated HTML.")

# --- Update n8n JSON ---
n8n_path = "scopus_evaluation_batch_workflow.json"
with open(n8n_path, "r", encoding="utf-8") as f:
    data = json.load(f)

nodes = data["nodes"]
connections = data["connections"]

# 1. Check if Batch Webhook already exists
batch_webhook_exists = any(node.get("name") == "Batch Webhook" for node in nodes)

if not batch_webhook_exists:
    # Find Read Excel / CSV node ID or name to connect to
    read_excel_node = next((node for node in nodes if "Excel" in node.get("name", "") and "Read" in node.get("name", "")), None)
    
    if read_excel_node:
        read_excel_name = read_excel_node["name"]
        
        # Create new webhook node
        nodes.append({
            "parameters": {
                "httpMethod": "POST",
                "path": "evaluate-batch",
                "responseMode": "onReceived",
                "options": {}
            },
            "id": "batch-webhook-node-id-1234",
            "name": "Batch Webhook",
            "type": "n8n-nodes-base.webhook",
            "typeVersion": 1,
            "position": [
                read_excel_node["position"][0] - 300,
                read_excel_node["position"][1] + 200
            ],
            "webhookId": "evaluate-batch-webhook-id"
        })
        
        # Connect Webhook to Read Excel
        if "Batch Webhook" not in connections:
            connections["Batch Webhook"] = {"main": [[{"node": read_excel_name, "type": "main", "index": 0}]]}
            
        print("Added Batch Webhook to n8n.")
    else:
        print("Could not find Read Excel node, cannot connect batch webhook.")

with open(n8n_path, "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
print("Updated n8n.")
