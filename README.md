<div align="center">

# 🔍 Trackr · Your Health Pattern Detective

**An LLM agent that finds the habits behind your symptoms, from your own data.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-Llama%203.3%2070B-F55036)
![pandas](https://img.shields.io/badge/pandas-charts-150458?logo=pandas&logoColor=white)

### 👉 [Try the live demo](https://trackr-yourhealthagent.streamlit.app)

</div>

---

## What it does

Tell Trackr *"I have a headache."* The agent then asks six quick questions, one at a time: sleep, water, skipped meals, screen time, exercise and stress. It logs the entry and gives you **one specific action to try today**.

As your history grows, Trackr connects the dots, for example: *"Every time you report fatigue, you slept under 6 hours and skipped lunch."* No generic wellness tips, just patterns from **your own logs**.

## Features

- 💬 **Conversational intake agent**: a system-prompted LLM runs a structured six-question interview, one question at a time, then commits the entry
- 🔍 **Pattern detection**: the LLM analyses your full history and labels each pattern *Strong*, *Moderate* or *Early signal*, with one habit change to test this week
- 📋 **Weekly AI wellness report**: overview, sleep, hydration, stress, win of the week and next-week focus
- 📈 **Charts**: most common symptoms, plus sleep, stress and water intake over time (pandas + Streamlit)
- 👤 **Multiple users**: each username gets its own separate log

## How it works

```mermaid
flowchart LR
    U[User] -->|"symptom"| A["Streamlit chat UI<br/>session state"]
    A -->|"system prompt +<br/>conversation"| L["Groq API<br/>Llama 3.3 70B"]
    L -->|"next question /<br/>today's action"| A
    A -->|"after 6 answers"| S[("Per-user log<br/>JSON")]
    S --> P["Pattern detection<br/>LLM over full history"]
    S --> W["Weekly report<br/>LLM over last 7 days"]
    S --> C["Charts<br/>pandas"]
```

- **Model:** `llama-3.3-70b-versatile`, served by Groq for low latency
- **Secrets:** the API key is read from `st.secrets` and never stored in the code
- **State:** Streamlit session state tracks the interview step, the collected habits and the logged-in user

## Run it locally

```bash
git clone https://github.com/alizein18/Trackr.git
cd Trackr
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` (it's already in `.gitignore`):

```toml
GROQ_API_KEY = "your_key_here"
```

Then start the app:

```bash
streamlit run app.py
```

## Disclaimer

Trackr spots patterns in self-reported habits. It isn't a medical device and doesn't give a diagnosis.

## Author

**Ali Zein**, Computer Engineering student at the Lebanese American University · [LinkedIn](https://www.linkedin.com/in/ali-zein-01183b368)
