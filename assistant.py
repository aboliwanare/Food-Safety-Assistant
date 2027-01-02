"""The brain: finds the right rules, then answers using only those rules."""
import json
import re
import time

import numpy as np
from dotenv import load_dotenv
from fastembed import TextEmbedding
from google import genai
from google.genai import errors

MODEL = "gemini-3.5-flash-lite"
NOT_FOUND = "I don't know. I couldn't find this in the Food Code."

PROMPT = """You help restaurant staff understand the rules below.

Staff use everyday words, so match by meaning, not exact words:
- chef, cook, kitchen staff, server = "food employee"
- customer = "consumer"
- restaurant, cafe = "food establishment"
- chicken, turkey, duck = "poultry"
- keeping food in a fridge = cold holding, or refrigerated food
- food that spoils, like meat, dairy, soup or cooked rice = "time/temperature control for safety food"

Answer the question using ONLY the rules below.
- Give the direct answer in the first sentence. Use 1 to 3 short sentences in plain English.
- Include exact temperatures and times, and any exception that changes the answer.
- Leave out facts that were not asked for.
- Put the rule number after each fact in square brackets, like [3-501.16].
- If none of the rules answer the question, reply with only: NOT_FOUND

RULES:
{rules}

QUESTION: {question}"""


class Assistant:
    def __init__(self):
        load_dotenv()
        self.client = genai.Client()
        self.embedder = TextEmbedding("BAAI/bge-small-en-v1.5")
        self.vectors = np.load("data/rule_vectors.npy")
        with open("data/rules.json") as f:
            self.chunks = json.load(f)
        self.rules = {}
        for c in self.chunks:
            rule = self.rules.setdefault(
                c["rule"], {"title": c["title"], "text": "", "first": c["page"], "last": c["page"]})
            rule["text"] += c["text"]
            rule["last"] = c["page"]

    def ask_ai(self, prompt, tries=4):
        for attempt in range(tries):
            try:
                reply = self.client.models.generate_content(
                    model=MODEL, contents=prompt,
                    config={"thinking_config": {"thinking_level": "low"}})
                return (reply.text or "NOT_FOUND").strip()
            except errors.APIError as e:
                if e.code not in (429, 500, 503) or attempt == tries - 1:
                    raise
                time.sleep(3 * 2 ** attempt)

    def search(self, question, max_rules=6):
        """Search with the question and an AI rewrite in the Food Code's own words."""
        rewrite = self.ask_ai(
            "Rewrite this question as a short search phrase, using the official "
            f"wording of the FDA Food Code. Reply with the phrase only.\n\n{question}")
        both = np.array([list(self.embedder.query_embed(t))[0] for t in (question, rewrite)])
        both = both / np.linalg.norm(both, axis=1, keepdims=True)
        scores = self.vectors @ both.mean(axis=0)
        found = {}
        for i in scores.argsort()[::-1][:20]:
            c = self.chunks[i]
            if c["rule"] not in found and len(found) < max_rules:
                found[c["rule"]] = c
        return found

    def answer(self, question):
        found = self.search(question)
        rules_text = "\n\n".join(
            f"[{number}] {c['title']}\n"
            + (self.rules[number]["text"] if len(self.rules[number]["text"]) < 8000 else c["text"])
            for number, c in found.items())
        reply = self.ask_ai(PROMPT.format(rules=rules_text, question=question))

        # Only keep rules we really gave the AI, so it can't invent a source
        brackets = " ".join(re.findall(r"\[([^\]]+)\]", reply))
        cited = [n for n in dict.fromkeys(re.findall(r"\d-\d{3}\.\d{2,3}", brackets)) if n in found]
        if "NOT_FOUND" in reply or not cited:
            return NOT_FOUND, []
        return reply, [{"rule": n, **self.rules[n]} for n in cited]
