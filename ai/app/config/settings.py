"""Runtime configuration. Every value can be overridden with an environment variable."""

import os

# Ollama is for LOCAL DEVELOPMENT ONLY; production will use Hugging Face (not implemented yet).
OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")
# Chosen by the Phase 3.1 A/B evaluation (evaluation/): clearly better than qwen3:4b on Arabic,
# Egyptian Arabic, mixed language and instruction following. Override with OLLAMA_MODEL.
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b-instruct-2507-q4_K_M")

# 0 = deterministic output; schema consistency matters more than variety here.
MODEL_TEMPERATURE = float(os.getenv("MODEL_TEMPERATURE", "0"))
# Upper bound for one model call, including loading the model into memory on a cold start.
MODEL_TIMEOUT_SECONDS = float(os.getenv("MODEL_TIMEOUT_SECONDS", "120"))
MODEL_CONTEXT_TOKENS = int(os.getenv("MODEL_CONTEXT_TOKENS", "8192"))
# Caps generation so a degenerate output cannot run forever.
MODEL_MAX_OUTPUT_TOKENS = int(os.getenv("MODEL_MAX_OUTPUT_TOKENS", "2048"))

# Only the most recent history messages are sent to the model.
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "10"))

# --- Backend Doctors API (Phase 4) -------------------------------------------
# The doctor catalogue lives in the team's Node.js backend. This service only
# reads from it: it never writes, and never sends symptoms, the user's message or
# any identifier upstream (only a specialty id and, optionally, a governorate).
DOCTORS_API_BASE_URL = os.getenv(
    "DOCTORS_API_BASE_URL", "https://vercel-hospital-management-system.vercel.app"
)
# Off by default: no real call is made until access has been confirmed with the
# backend team. Local development and tests use mocked responses.
DOCTORS_API_ENABLED = os.getenv("DOCTORS_API_ENABLED", "false").lower() == "true"
# Optional bearer token. The supplied router does not apply `protect` to these
# GET handlers, but the live deployment may differ, so this stays configurable.
DOCTORS_API_TOKEN = os.getenv("DOCTORS_API_TOKEN") or None
# A slow catalogue must never hold up medical guidance: on timeout the answer is
# returned with recommended_doctors = [].
DOCTORS_API_TIMEOUT_SECONDS = float(os.getenv("DOCTORS_API_TIMEOUT_SECONDS", "5"))
# The specialty catalogue changes rarely; cache it to avoid a request per chat.
DOCTORS_SPECIALTY_CACHE_SECONDS = float(
    os.getenv("DOCTORS_SPECIALTY_CACHE_SECONDS", "300")
)
# How many doctors to return at most.
MAX_RECOMMENDED_DOCTORS = int(os.getenv("MAX_RECOMMENDED_DOCTORS", "3"))
# `governorate` is an exact database filter with no normalization upstream, and
# the accepted vocabulary is unverified, so an unmatched value would look like
# "no doctors" rather than a bad filter. Until the vocabulary is confirmed the
# request is not filtered by governorate; a matching governorate is instead
# preferred during ranking, which can never produce a false empty result.
DOCTORS_FILTER_BY_GOVERNORATE = (
    os.getenv("DOCTORS_FILTER_BY_GOVERNORATE", "false").lower() == "true"
)
