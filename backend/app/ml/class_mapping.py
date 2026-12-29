classes = [
    "Organic / Biodegradable",
    "Plastic",
    "Paper",
    "Cardboard",
    "Glass",
    "Metal",
    "Electronic Waste",
    "Sanitary Waste",
    "Hazardous Waste",
    "Mixed / Residual Waste",
]
trashnet = dict(
    zip(
        ["plastic", "paper", "cardboard", "glass", "metal", "trash"],
        classes[1:6] + classes[-1:],
    )
)
