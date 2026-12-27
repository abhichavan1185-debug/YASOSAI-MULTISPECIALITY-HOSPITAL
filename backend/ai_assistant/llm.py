"""LLM provider abstraction. Credentials come only from environment-backed Django settings."""
import hashlib
import json
import math
import re

from django.conf import settings


class LLMProvider:
    name = "base"

    def chat(self, messages, tools):
        """Returns {"content": str|None, "tool_calls": [{"id", "name", "arguments": dict}]}"""
        raise NotImplementedError

    def embed(self, texts):
        raise NotImplementedError

    embedding_model = "none"


class OpenAICompatibleProvider(LLMProvider):
    """Works with OpenAI and any server exposing the OpenAI chat-completions API."""

    name = "openai-compatible"

    def __init__(self):
        from openai import OpenAI
        cfg = settings.AI_SETTINGS
        self.client = OpenAI(base_url=cfg["BASE_URL"], api_key=cfg["API_KEY"], timeout=60)
        self.model = cfg["CHAT_MODEL"]
        self.embedding_model = cfg["EMBEDDING_MODEL"]

    def chat(self, messages, tools):
        kwargs = {"model": self.model, "messages": messages, "temperature": 0.1}
        if tools:
            kwargs["tools"] = tools
            kwargs["tool_choice"] = "auto"
        msg = self.client.chat.completions.create(**kwargs).choices[0].message
        calls = []
        for tc in msg.tool_calls or []:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            call_dict = {"id": tc.id, "name": tc.function.name, "arguments": args}
            if hasattr(tc, "extra_content") and tc.extra_content:
                call_dict["extra_content"] = tc.extra_content
            calls.append(call_dict)
        return {"content": msg.content, "tool_calls": calls, "raw_message": msg}

    def embed(self, texts):
        resp = self.client.embeddings.create(model=self.embedding_model, input=texts)
        return [d.embedding for d in resp.data]


class HashingEmbedder:
    """Deterministic offline embedding (hashed bag-of-words). Lower quality than a real model, but needs no network."""

    DIM = 256
    model_name = "local-hashing-256"

    @classmethod
    def embed_one(cls, text):
        vec = [0.0] * cls.DIM
        for tok in re.findall(r"[a-z0-9]+", text.lower()):
            if len(tok) < 3:
                continue
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            vec[h % cls.DIM] += 1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


class RuleBasedProvider(LLMProvider):
    """Offline fallback: routes questions to authorised tools by keyword and formats ONLY the tool results.
    It cannot reason beyond the tools and never invents data."""

    name = "rule-based-fallback"
    embedding_model = HashingEmbedder.model_name

    def embed(self, texts):
        return [HashingEmbedder.embed_one(t) for t in texts]

    def chat(self, messages, tools):
        from .formatters import ResultFormatter
        names = {t["function"]["name"] for t in tools}
        last = messages[-1]
        if last["role"] == "tool":
            # Compose the final answer from every tool result since the last user message.
            parts = []
            for m in reversed(messages):
                if m["role"] == "user":
                    break
                if m["role"] == "tool":
                    parts.append(ResultFormatter.format(m.get("name", ""), json.loads(m["content"])))
            return {"content": "\n\n".join(reversed(parts)), "tool_calls": []}
        text = last["content"].lower()
        raw = last["content"]
        call = self.route(text, raw, names)
        if call is None:
            return {"content": ResultFormatter.help(sorted(names)), "tool_calls": []}
        return {"content": None, "tool_calls": [{"id": "call_1", "name": call[0], "arguments": call[1]}]}

    @staticmethod
    def route(text, raw, names):
        def has(*words):
            return any(w in text for w in words)

        code = re.search(r"\bYH\d{6,}\b", raw.upper())
        if code and "patient_summary" in names:
            return "patient_summary", {"patient_id": code.group(0)}
        if has("policy", "policies", "protocol", "procedure", "guideline", "visiting hours", "sop") and "search_hospital_policies" in names:
            return "search_hospital_policies", {"query": raw}
        if has("operational report", "daily report", "hospital summary", "overview") and "operational_report" in names:
            return "operational_report", {}
        if has("registered", "new patient") and "patients_registered" in names:
            return "patients_registered", {}
        if has("admitted", "inpatient", "in-patient") and "admitted_patients_count" in names:
            return "admitted_patients_count", {}
        if has("bed") and "available_beds" in names:
            return "available_beds", {}
        if has("doctor") and has("available", "today", "on duty") and "doctors_available_today" in names:
            return "doctors_available_today", {}
        if has("lab", "laboratory") and "pending_lab_reports" in names:
            return "pending_lab_reports", {}
        if has("medicine", "stock", "running low", "pharmacy") and "low_stock_medicines" in names:
            return "low_stock_medicines", {}
        if has("revenue", "collection", "income", "billing") and "revenue_summary" in names:
            return "revenue_summary", {}
        if has("appointment") and "pending_appointments" in names:
            return "pending_appointments", {}
        return None


class ProviderFactory:
    @staticmethod
    def get():
        if settings.AI_SETTINGS["API_KEY"]:
            try:
                return OpenAICompatibleProvider()
            except Exception:  # missing package or bad config -> safe fallback
                pass
        return RuleBasedProvider()
