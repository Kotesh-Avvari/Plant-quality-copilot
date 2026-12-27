"""LLM generation hook: set OPENAI_API_KEY / use local model; extractive fallback keeps citations."""
import os
def generate(question,contexts):
 if not os.getenv("OPENAI_API_KEY"):
  return contexts[0][1]+f" [{contexts[0][0]}]" if contexts else "Not in SOPs."
 # Real LLM call goes here with prompt: answer ONLY from contexts, cite, refuse if absent.
 raise NotImplementedError("Wire provider SDK")
