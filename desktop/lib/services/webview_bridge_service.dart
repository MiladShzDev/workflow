  static bool _looksLikeTransientProviderState(
    String response,
  ) {
    final normalized = _normalize(response);

    const transientExactValues = {
      "analyzing",
      "thinking",
      "loading",
      "typing",
      "generating",
      "searching",
      "working",
      "just a moment",
      "chatgpt said:",
    };

    if (transientExactValues.contains(normalized)) {
      return true;
    }

    return false;
  }
