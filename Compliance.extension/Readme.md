Compliance.py — Building-Code Compliance Helper for Revit

A pyRevit extension that adds a Compliance ribbon to Revit and lets you run regulatory “RAG” queries (e.g. building setbacks, plot ratios) against a remote API.
this project is forked from https://github.com/houssameehsain/mmrag_hackathon and was done in collaboration with Houssame Eddine H'Sain, Iris Zhu, Joshua Stellini, Kaiyu Zhou and Max Jefferys for Arch_Manu Hackathon in July 2025

🚀 Features

Quick-toggle building‐type buttons (Aged Care, Child Care, Commercial, …)

Query button brings up a dialog, sends your question to a RAG API, and displays the answer

Easily extendable — leave empty pushbuttons for your own Python scripts

🔧 Prerequisites

Autodesk Revit (2022+)

pyRevit (Master release recommended)

A running RAG API endpoint (e.g. FastAPI at http://127.0.0.1:5000/query)

API keys / URL in a .env file under lib/

📦 Installation

Clone the repo

git clone https://github.com/FarrukhMemon/mmrag_hackathon.git
cd mmrag_hackathon

Install extension

robocopy .\Compliance.extension "%APPDATA%\pyRevit-Master\extensions\Compliance.extension" /E

Restart Revit (or reload pyRevit)

You’ll see a new Compliance tab in the ribbon.

⚙️ Configuration

Copy lib/Compliance.env.example → lib/Compliance.env.

Open lib/Compliance.env and set:

MMREG_API=http://127.0.0.1:5000/query
OPENAI_API_KEY=sk-…
QDRANT_API_KEY=hf-…
QDRANT_URL=https://example.qdrant.cloud

Save and reload.

🎯 Usage

Click Compliance ▶ Query

Enter your compliance question in the dialog.

Click OK — the extension calls your API and shows the response.

Use building‑type toggles to tag context automatically.

📂 Structure

Compliance.extension/
├─ Compliance.tab/
│  └─ Compliance.panel/
│     ├─ Query.pushbutton/       ← Query script & icon
│     └─ BuildingTypes.stack/
│        ├─ AgedCare.pushbutton/
│        └─ … (other types)
└─ lib/
   ├─ compliance_buttons.py     ← common UI functions
   ├─ MM/
   │  ├─ utils/
   │  │  ├─ api.py               ← HTTP wrapper
   │  │  ├─ state.py             ← local state store
   │  │  └─ __init__.py
   │  └─ __init__.py
   └─ Compliance.env.example    ← copy → `Compliance.env`

🤝 Contributing

Fork

Add/modify pushbuttons under Compliance.tab

Update lib/ code

Submit PR

📄 License

MIT — see LICENSE for details.

