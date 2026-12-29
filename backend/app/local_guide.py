"""Local extractive assistant. Retrieve a topic, then render only the caller's authorized evidence."""

from pathlib import Path
from functools import lru_cache
import re
ASSETS = Path(__file__).resolve().parents[1] / "semantic"

TOPICS = {
    "schedule": "When does my ward have a collection, pickup, pick up or handover?",
    "total": "How many kilograms of waste did I generate? How much trash did we record in the ledger?",
    "diversion": "How much was verified as diverted, reused, recycled or composted?",
    "accuracy": "What is my segregation accuracy? How well did I sort waste in the audit?",
    "contamination": "What is my contamination rate in the dry recyclable stream?",
    "collection": "How much did the worker collect and what percentage of pickups were completed?",
}
ALIASES = {
    "Hazardous Waste": "batteries battery chemicals paint hazardous",
    "Electronic Waste": "electronic electronics smartphone laptop cables charger earphones ewaste phone computer",
    "Sanitary Waste": "diaper sanitary nappies napkin diapers",
    "Organic / Biodegradable": "biodegradable vegetable peel peels scraps bananas banana leftover leftovers food organic",
    "Plastic": "PET plastic polythene shampoo",
    "Glass": "glass glassware",
    "Cardboard": "cardboard cartons carton pizza box",
    "Metal": "metal aluminium aluminum tin cans steel",
    "Paper": "paper magazine newspaper newspapers",
    "Mixed / Residual Waste": "mixed residual",
}


@lru_cache(maxsize=1)
def encoder():
    import onnxruntime as ort
    from tokenizers import Tokenizer

    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    tok = Tokenizer.from_file(str(ASSETS / "tokenizer.json"))
    tok.enable_padding()
    tok.enable_truncation(max_length=128)
    session = ort.InferenceSession(
        str(ASSETS / "encoder.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )
    return tok, session


def embed(lines):
    import numpy as np

    tok, model = encoder()
    tokens = tok.encode_batch(lines)
    fields = {
        "input_ids": "ids",
        "attention_mask": "attention_mask",
        "token_type_ids": "type_ids",
    }
    batch = {
        k: np.asarray([getattr(t, f) for t in tokens], dtype=np.int64)
        for k, f in fields.items()
        if k in {i.name for i in model.get_inputs()}
    }
    vec = model.run(None, batch)[0]
    mask = batch["attention_mask"][:, :, None]
    out = (vec * mask).sum(axis=1) / mask.sum(axis=1)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-8)


@lru_cache(maxsize=3)
def index(lines):
    return embed(list(lines))


def answer(question, ctx):
    lead = "Current workspace · "
    rules = {c["name"]: c for c in ctx["categories"]}
    lines = {
        **TOPICS,
        **{
            name: "How to sort and dispose of " + name + " " + ALIASES.get(name, "")
            for name in rules
        },
    }
    q = question.lower()
    keywords = {
        "schedule": r"schedule|when.*(pickup|pick up|collect)|next pickup",
        "accuracy": r"accuracy|sorting score",
        "contamination": r"contamination rate|contaminant",
        "diversion": r"divert|diversion|verified|how much.*recycled",
        "total": r"generated|how much waste|total waste",
        "collection": r"collected|completion rate",
    }
    topic = next((k for k, p in keywords.items() if re.search(p, q)), None)
    if not topic:
        match = [
            k
            for k, a in ALIASES.items()
            if k in rules and set(a.lower().split()) & set(re.findall("[a-z]+", q))
        ]
        # Preserve safety-critical routes over a less specific packaging term.
        if match:
            topic = match[0]
    if not topic and (ASSETS / "encoder.onnx").exists():
        scores = index(tuple(lines.values())) @ embed([question])[0]
        if scores.max() >= 0.45:
            topic = list(lines)[int(scores.argmax())]
    if topic in rules:
        r = rules[topic]
        return (
            lead
            + topic
            + " • "
            + r["stream"]
            + ". "
            + r["instruction"]
            + " Avoid this mistake — "
            + r["mistake"]
            + ". Source — "
            + r["source"]
        )
    if topic == "schedule":
        return (
            lead
            + " / ".join(
                n + " — " + (a or "No schedule published") for n, a in ctx["schedules"]
            )
            if ctx["schedules"]
            else "No schedule published."
        )
    n = ctx["last_28_days"]

    def rate(k):
        return str(n[k]) + "%" if n[k] != None else "unavailable"

    facts = {
        "total": f"Recorded mass {n['generated']} kg across {n['active']} active households.",
        "accuracy": f"Sorting accuracy {rate('accuracy')}. Correct mass {n['correct']} kg of {n['audited']} kg audited.",
        "diversion": f"Verified diversion {n['diverted']} kg ({rate('diversion')}). Recycled {n['Recycled']} kg, reused {n['Reused']} kg, composted {n['Composted']} kg.",
        "contamination": f"Contamination {rate('contamination')}. Contaminant mass {n['contaminant']} kg of {n['stream']} kg audited recyclables.",
        "collection": f"Collected {n['collected']} kg. Completion {rate('completion')}.",
    }
    if topic in facts:
        return (
            lead
            + "Last 28 days · "
            + (
                facts[topic]
                if n["active"]
                else "No records. No impact can be calculated."
            )
        )
    return "I could not match this question. Specify a material, ask about your pickup schedule or ask for verified diversion."
