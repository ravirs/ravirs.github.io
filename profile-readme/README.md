# Hi, I'm Ravindra

**Software architect.** I design data platforms by day. To understand the engines underneath, I rebuild them from scratch: storage engines, a Kafka, an Iceberg, a Spark, Raft, CRDTs and a container runtime, each tested and benchmarked. I also ship small, private iPhone apps and build AI agent and vision tools.

🌐 **[ravirs.github.io](https://ravirs.github.io)**: everything in one place · 💼 [LinkedIn](https://www.linkedin.com/in/ravindra-sawant-7164193/)

`Python` `Java` `Go` `Swift / SwiftUI` `SQL` `Spark` `Kafka` `Azure Data Factory` `Synapse` `FastAPI` `Streamlit` `Next.js` `LLM agents` `MCP` `Gemini Live API` `Docker`

## Fifteen systems, built from scratch

Storage engines, Kafka-, Iceberg- and Spark-style systems, Raft, CRDTs, an MCP gateway and a Go container runtime, each in its own tested, benchmarked repo. [How they're built](https://ravirs.github.io/work/systems.html).

`60/60 core requirements verified` · `115 acceptance tests passing` · `44/44 benchmark targets met`

| Area | Repos |
|---|---|
| **Storage & data systems** | [Strata](https://github.com/ravirs/strata) (LSM-tree key-value engine) · [Tidelog](https://github.com/ravirs/tidelog) (Kafka-style log broker) · [Floe](https://github.com/ravirs/floe) (Iceberg-style table format) · [Flint](https://github.com/ravirs/flint) (Spark-style batch engine) · [Watermark](https://github.com/ravirs/watermark) (Event-time stream processor) · [Warden](https://github.com/ravirs/warden) (Data governance catalog) · [SnapshotDB](https://github.com/ravirs/snapshotdb) (MVCC transaction engine) |
| **AI infrastructure** | [Nearline](https://github.com/ravirs/nearline) (HNSW vector index) · [KVPager](https://github.com/ravirs/kvpager) (Paged KV cache) · [Batchwise](https://github.com/ravirs/batchwise) (LLM inference scheduler) · [Steadyhand](https://github.com/ravirs/steadyhand) (Durable agent runtime) · [Toolgate](https://github.com/ravirs/toolgate) (MCP gateway) |
| **Distributed systems** | [Quorum](https://github.com/ravirs/quorum) (Raft consensus simulator) · [Tandem](https://github.com/ravirs/tandem) (CRDT collaborative editor) · [Burrow](https://github.com/ravirs/burrow) (Container runtime in Go) |

Also: [RoboLake](https://github.com/ravirs/robolake): Ingests robot demonstrations, catches camera-to-robot clock drift, quarantines bad episodes and publishes checksummed dataset versions you can trace and diff.

Also: [NYC payroll data pipelines](https://github.com/ravirs/Data-Integration-Pipelines-for-NYC-Payroll-Data-Analytics): End-to-end Azure ETL: raw payroll files into Data Lake Gen2, cleaned by Data Flows, loaded into Azure SQL and Synapse, orchestrated by Data Factory.

## iPhone apps

Private, offline-first, no accounts or tracking.

| App | What it does | Links |
|---|---|---|
| **Clearspoke** | A private speaking coach: record a take, see your fillers, pace and pauses, get one thing to fix, then try again. | [App Store](https://apps.apple.com/us/app/clearspoke-speaking-coach/id6837568923) · [support](https://ravirs.github.io/clearspoke/) · [details](https://ravirs.github.io/work/clearspoke.html) |
| **Swingprint** | Set the phone on a tripod and swing: it keeps every real shot, replays it in slow motion and marks your key positions. | [App Store](https://apps.apple.com/us/app/swingprintv2/id6837568648) · [support](https://ravirs.github.io/swingprint-support/) · [details](https://ravirs.github.io/work/swingprint.html) |
| **Bellwood** | A quiet meditation timer: choose how long to sit, begin with a bell, and sit in silence until the bell sounds again. | Coming to the App Store · [support](https://ravirs.github.io/bellwood-site/support.html) · [details](https://ravirs.github.io/work/bellwood.html) |
| **Little Letter Lab** | Handwriting practice for young children: watch, trace, then write every letter and number, now with cursive. | Coming to the App Store · [support](https://ravirs.github.io/littleletterlab/) · [details](https://ravirs.github.io/work/littleletterlab.html) |
| **Flashy Flashcards Friends** | Flip, count and play: numbers, colours, shapes, letters, sight words and first maths, all read aloud. | [App Store](https://apps.apple.com/us/app/flashy-flashcards-friends/id6823771710) · [support](https://ravirs.github.io/flashy-friends/) · [details](https://ravirs.github.io/work/flashy-friends.html) |
| **Phonics Cards** | 120 phonogram cards, 480 illustrated words with tap-to-hear audio, and 120 sentences read aloud with word highlighting. | [App Store](https://apps.apple.com/us/app/phonics-cards-for-kids/id6823733088) · [support](https://ravirs.github.io/phonics-cards/support.html) · [details](https://ravirs.github.io/work/phonics-cards.html) |

## AI agents, vision & quant tools

- **[InterviewAce](https://github.com/ravirs/AIInterviewCoach)**: Real-time mock interviews by voice, with webcam body-language notes and a four-part scorecard at the end.
- **[TradingAgents Streamlit UI](https://github.com/ravirs/TradingAgentsStreamlitUI)**: A Streamlit control room for the open-source TradingAgents framework: watch analyst, researcher, trader and risk agents debate a ticker.
- **[AlgoStrategy backtester](https://github.com/ravirs/Algostrategy0212)**: Backtests seven rule-based trading strategies on two decades of daily data and compares return with drawdown in a Streamlit dashboard.
- **[VLM + SAM 3 explorer](https://github.com/ravirs/vlm-sam3-explorer)**: A small vision-language model names what's in an image, then SAM 3 segments each concept, with measurements, in a Streamlit app.
- **[SpeakCoach AI](https://github.com/ravirs/ToastmastersAI)**: Record a practice speech in the browser and get Toastmasters-style feedback on fillers, pace and structure.
- **[SpeakBetter](https://github.com/ravirs/speakbetter)**: A Toastmasters companion: record a speech, get filler, pace and pause feedback, track your Pathways projects and run club meetings.
- **[Template-driven deck generator](https://github.com/ravirs/pptllm)**: Upload your own PowerPoint template; an LLM fills its real layouts and placeholders through structured outputs, then you refine slides by chat.
- **[Reachy ReadAlong](https://github.com/ravirs/reachy_readalong)**: A Reachy Mini robot reads text aloud with expressive head motion, controlled from a small Flask web panel.
- **[Receipt price-drop agent](https://github.com/ravirs/costco-bot-agent)**: Send a photo of a receipt over WhatsApp; a vision agent reads the items and a daily job checks for price drops you could claim.
- **[QuantStrategies Hub](https://github.com/ravirs/QuantStrategiesHub)**: A strategy showcase with a page per trading strategy, a community ideas board and sign-in, built on Next.js and Firebase.

## How I work

Requirements first, tests that trace back to them, and benchmarks reported as met *or missed*. Many of these projects were built with AI pair programmers, mostly Claude Code. The product decisions, architecture, review and verification are mine: I write the requirements, read the code, run the tests and break things on purpose.

<sub>Generated from the same manifests as [ravirs.github.io](https://ravirs.github.io).</sub>
