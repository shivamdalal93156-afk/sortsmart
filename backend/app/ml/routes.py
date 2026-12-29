ROUTES = {
    "Cardboard": "Dry",
    "Paper": "Dry",
    "Metal": "Dry",
    "Glass": "Dry",
    "Plastic": "Dry",
    "Organic / Biodegradable": "Organic",
    "Hazardous Waste": "Battery",
    "Electronic Waste": "Electronic",
    "Sanitary Waste": "Sanitary",
    "Mixed / Residual Waste": "Residual",
}


def routing(names, probs):
    scores = {}
    for name, p in zip(names, probs):
        k = ROUTES[name]
        scores[k] = scores.get(k, 0.0) + float(p)
    target = ROUTES[names[max(range(len(names)), key=lambda i: probs[i])]]
    alt = max((k for k in scores if k != target), key=scores.get)
    return dict(target=target, alternative=alt, risk=max(0.0, 1.0 - scores[target]))
