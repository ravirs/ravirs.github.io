#!/usr/bin/env bash
# Repo descriptions, topics and website links that point back to the hub.
# Prints the gh commands by default. They change repository settings, so run with --apply only after you've approved them.
set -euo pipefail
APPLY=${1:-}
H=https://ravirs.github.io
run() { if [[ "$APPLY" == "--apply" ]]; then echo "+ $*"; "$@"; else printf '%q ' "$@"; echo; fi; }

# repo | description ("" = keep current) | website | topics
while IFS='|' read -r repo desc site topics; do
  [[ -z "$repo" || "$repo" == \#* ]] && continue
  args=(gh repo edit "ravirs/$repo" --homepage "$site")
  [[ -n "$desc" ]] && args+=(--description "$desc")
  for t in ${topics//,/ }; do args+=(--add-topic "$t"); done
  run "${args[@]}"
done <<TABLE
AIInterviewCoach||$H/work/interviewace.html|gemini,ai-agents,fastapi,nextjs,voice,interview-practice
TradingAgentsStreamlitUI|Streamlit UI and batch runner for the open-source TradingAgents multi-agent LLM framework|$H/work/tradingagents-ui.html|llm,multi-agent,streamlit,langchain,finance
Algostrategy0212||$H/work/algostrategy.html|backtesting,algorithmic-trading,streamlit,python,pandas
ToastmastersAI|SpeakCoach AI: record a speech and get Toastmasters-style feedback (Whisper + GPT-4o, Streamlit)|$H/work/speakcoach.html|speech,llm,openai,streamlit,public-speaking
pptllm|Template-driven LLM PowerPoint generator and chat editor (structured outputs + python-pptx)|$H/work/pptllm.html|llm,powerpoint,python-pptx,structured-outputs,streamlit
reachy_readalong|Reachy Mini reads text aloud with expressive head motion; Flask control panel|$H/work/reachy-readalong.html|robotics,reachy,text-to-speech,flask,python
Data-Integration-Pipelines-for-NYC-Payroll-Data-Analytics|Azure Data Factory ETL for NYC payroll analytics: Data Lake Gen2, Data Flows, Azure SQL and Synapse|$H/work/nyc-payroll-pipelines.html|data-engineering,azure-data-factory,etl,synapse,azure
clearspoke||$H/clearspoke/|ios,iphone-app,privacy
swingprint-support||$H/swingprint-support/|ios,iphone-app,golf,privacy
bellwood-site||$H/bellwood-site/|ios,iphone-app,meditation,privacy
littleletterlab||$H/littleletterlab/|ios,ipad-app,handwriting,kids,privacy
flashy-friends||$H/flashy-friends/|ios,iphone-app,kids,education,privacy
phonics-cards||$H/phonics-cards/|ios,iphone-app,phonics,kids,education,privacy
vlm-sam3-explorer|Concept segmentation explorer: a small VLM names what's in an image, SAM 3 segments it (Streamlit)|$H/work/vlm-sam3-explorer.html|computer-vision,sam3,segmentation,vlm,streamlit,pytorch
speakbetter|SpeakBetter: Toastmasters companion with speech feedback, Pathways tracking and meeting tools (FastAPI + Expo)|$H/work/speakbetter.html|public-speaking,toastmasters,fastapi,react-native,expo,speech
QuantStrategiesHub|QuantStrategies Hub: trading-strategy showcase and community ideas board (Next.js + Firebase prototype)|$H/work/quant-strategies-hub.html|nextjs,firebase,trading-strategies,typescript
costco-bot-agent|Receipt price-drop agent: WhatsApp photo in, Gemini vision extraction, daily price checks (FastAPI)|$H/work/price-drop-agent.html|ai-agents,gemini,whatsapp,twilio,fastapi,supabase
TABLE

# Empty or README-only public repos are kept as they are (your decision, 2026-11-28).

# Pinned repositories can only be set in the browser: github.com/ravirs → "Customize your pins". Suggested six:
#   strata · tidelog · quorum · steadyhand · AIInterviewCoach · Data-Integration-Pipelines-for-NYC-Payroll-Data-Analytics
#   (three systems repos, one from each area, plus your strongest app-side and data-pipeline repos)
