<div align="center">

# 🔍 Trackr · Your Health Pattern Detective

**An LLM agent that finds the habits behind your symptoms, from your own data.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-gpt--oss--120b-F55036)
![Eval](https://img.shields.io/badge/eval-v2%2097%25%20%C2%B7%20FP%2060%25%E2%86%9214%25-2ea44f)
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
    A -->|"system prompt +<br/>conversation"| L["Groq API<br/>gpt-oss-120b"]
    L -->|"next question /<br/>today's action"| A
    A -->|"after 6 answers"| S[("Per-user log<br/>JSON")]
    S --> P["Pattern detection<br/>LLM over full history"]
    S --> W["Weekly report<br/>LLM over last 7 days"]
    S --> C["Charts<br/>pandas"]
```

- **Model:** `openai/gpt-oss-120b` on Groq, chosen by the eval below (it replaced Llama 3.3 70B after Groq retired it)
- **Secrets:** the API key is read from `st.secrets` and never stored in the code
- **State:** Streamlit session state tracks the interview step, the collected habits and the logged-in user

## Evaluation

Does Trackr actually find the right habit? [`eval/run_eval.py`](eval/run_eval.py) checks this.

- **40 synthetic users**, each with 10 days of logs in Trackr's own format (seed 7, reproducible)
- **30 planted cases:** one habit (sleep, water, meals, screen time, exercise or stress) is bad on every symptom day and fine on every symptom-free day, with 5 cases per habit. Other habits vary at random, and the generator rejects any case that a second habit could also explain.
- **10 controls:** no habit explains the symptom, so the right answer is `none`
- The model answers in **JSON** (`habit`, `confidence`, `reason`). It's scored by **exact match**, with no LLM judge.

### Results (prompt v1, temperature 0)

| Model | Overall accuracy | Planted habit found | Controls correctly `none` | Valid JSON |
|---|---:|---:|---:|---:|
| **openai/gpt-oss-120b** | **85.0%** | 30/30 | 4/10 | 100% |
| openai/gpt-oss-20b | 82.5% | 30/30 | 3/10 | 100% |

**What this shows:** both models always find a real pattern, but they **over-call patterns that aren't there**: 6 or 7 false alarms in 10 controls. In a health app, a false "your headaches come from screen time" is the failure that matters most. Prompt v2 adds an explicit decision rule to target it (`--prompt v2`).

### Prompt v2: fixing false alarms

| Model · prompt | Accuracy | Planted habit found | Controls correctly `none` | False-positive rate |
|---|---:|---:|---:|---:|
| gpt-oss-120b · v1 | 85.0% (34/40) | 30/30 | 4/10 | 60% |
| gpt-oss-120b · v2 | **97.2% (35/36 answered)** | 29/29 | 6/7 | **14%** |
| gpt-oss-20b · v1 | 82.5% (33/40) | 30/30 | 3/10 | 70% |
| gpt-oss-20b · v2 | **92.5% (37/40)** | 28/30 | **9/10** | **10%** |

**The decision rule cut false alarms sharply for both models** (60% → 14% for 120b, 70% → 10% for 20b) while still finding nearly every real pattern. A few v2 calls hit Groq's free-tier daily token limit: 4 for 120b (cases 37 to 40, left out of its row above) and 1 for 20b (counted as wrong). The raw summary files score errors as wrong.

Raw predictions and the generated cases are in [`eval/results/`](eval/results/). Latency isn't reported because Groq's free-tier rate limit dominated it.

```bash
export GROQ_API_KEY=...      # PowerShell: $env:GROQ_API_KEY="..."
python eval/run_eval.py --prompt v1 --models openai/gpt-oss-120b openai/gpt-oss-20b
```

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
