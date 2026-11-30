def export_status(state: str) -> tuple[int, str]:
    """Return the synthetic API response for a stored export state."""
    responses = {
        "active": (200, "export_ready"),
        "missing": (404, "export_missing"),
        "withdrawn": (410, "export_withdrawn"),
    }
    return responses[state]
