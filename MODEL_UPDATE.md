# Model Update Guide

## Where to update models
- LLM client selection: backend/app/services/llm_client.py
- Provider-specific clients:
  - backend/app/services/openai_client.py
  - backend/app/services/gemini_client.py
  - backend/app/services/lmstudio_client.py
  - backend/app/services/deepseek_client.py
- Default model names: backend/app/core/config.py

## Add a new model
1) Add defaults in backend/app/core/config.py
2) Ensure provider client supports it
3) Update capability flags if needed: backend/config/model_capabilities.json
