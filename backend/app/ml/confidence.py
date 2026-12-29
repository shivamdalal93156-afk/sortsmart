def review(score, stream):
    return score is None or score < 0.8 or stream in ("Special", "Residual")
