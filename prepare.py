"""Run once: turns the Food Code PDF into searchable rules."""
import json
import re

import numpy as np
from fastembed import TextEmbedding
from pypdf import PdfReader

FIRST_PAGE, LAST_PAGE = 29, 194                                # the pages that hold the rules
RULE = re.compile(r'^\s*(\d-\d{3}\.\d{2,3})\s+([A-Z"*].*)$')   # 3-501.16 Hot and Cold Holding
GROUP = re.compile(r'^\s*\d-\d{3}\s+([A-Z].*)$')               # 2-402 Hair Restraints


def make_rule_chunks(pages, size=1000):
    chunks, group = [], ""
    for page_number in range(FIRST_PAGE, LAST_PAGE + 1):
        for line in pages[page_number - 1].split("\n")[2:]:
            line = line.replace("*", "").strip()
            if GROUP.match(line):
                group = GROUP.match(line).group(1)
                continue
            rule = RULE.match(line)
            if rule:
                chunks.append({"rule": rule.group(1), "title": f"{group}: {rule.group(2)}",
                               "page": page_number, "text": ""})
            elif chunks:
                if len(chunks[-1]["text"]) + len(line) > size:
                    chunks.append({**chunks[-1], "page": page_number, "text": ""})
                chunks[-1]["text"] += line + " "
    return chunks


if __name__ == "__main__":
    reader = PdfReader("data/food_code_2026.pdf")
    chunks = make_rule_chunks([page.extract_text() or "" for page in reader.pages])

    embedder = TextEmbedding("BAAI/bge-small-en-v1.5")
    vectors = np.array(list(embedder.embed([c["title"] + ". " + c["text"] for c in chunks])))
    vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)

    with open("data/rules.json", "w") as f:
        json.dump(chunks, f)
    np.save("data/rule_vectors.npy", vectors.astype("float32"))
    print(f"Saved {len({c['rule'] for c in chunks})} rules in {len(chunks)} chunks")
