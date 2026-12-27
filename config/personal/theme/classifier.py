def classify(
    analysis,
    config,
    previous_mode=None
):
    preference = config.get(
        "mode",
        "auto"
    )

    if preference in ("light", "dark"):
        return preference

    settings = config.get(
        "analysis",
        {}
    )

    light_threshold = settings.get(
        "lightThreshold",
        0.58
    )

    dark_threshold = settings.get(
        "darkThreshold",
        0.42
    )

    median = analysis["medianLightness"]

    bright = analysis["brightCoverage"]

    dark = analysis["darkCoverage"]

    score = (
        median * 0.65
        + analysis["meanLightness"] * 0.20
        + (bright - dark + 1) * 0.075
    )

    if score >= light_threshold:
        return "light"

    if score <= dark_threshold:
        return "dark"

    if previous_mode in ("light", "dark"):
        return previous_mode

    return "light" if score >= 0.5 else "dark"