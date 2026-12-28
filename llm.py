"""LLM generation hook.

No provider SDK is wired yet. With or without OPENAI_API_KEY this returns the
extractive, cited answer from the top retrieved context — it never raises and
never invents text. Wire a provider here later with the prompt rule:
answer ONLY from contexts, cite the SOP, refuse if absent.
"""
import os

def generate(question, contexts):
    if not contexts:
        return "Not in SOPs. Escalate to shift quality lead."
    title, text = contexts[0][0], contexts[0][1]
    return f"{text} [{title}]"

def provider_status():
    return "extractive fallback (no LLM provider wired)" if not os.getenv("OPENAI_API_KEY") \
        else "OPENAI_API_KEY set but provider not wired yet — extractive fallback in use"
