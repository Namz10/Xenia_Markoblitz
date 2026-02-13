"""
Topic Synthesis — Filter low-signal tokens and synthesize meaningful interests.

This module addresses the problem of GitHub languages (HTML, CSS, JavaScript)
being treated as professional interests, leading to poor outreach quality.
"""

import logging
from typing import List

logger = logging.getLogger(__name__)


def filter_low_signal_tokens(tokens: List[str]) -> List[str]:
    """
    Remove low-signal programming languages and noise tokens.
    
    Filters out common web/config languages that don't indicate meaningful
    professional interests (HTML, CSS, Shell scripts, etc.).
    
    Args:
        tokens: List of raw tokens (e.g., GitHub languages, keywords)
    
    Returns:
        Filtered list with low-signal tokens removed
    
    Examples:
        >>> filter_low_signal_tokens(["Python", "HTML", "CSS", "Rust"])
        ['Python', 'Rust']
        
        >>> filter_low_signal_tokens(["Jupyter Notebook", "Makefile", "C++"])
        ['Jupyter Notebook', 'C++']
    """
    LOW_SIGNAL = {
        "html",
        "css",
        "shell",
        "batchfile",
        "makefile",
        "dockerfile",
        "yaml",
        "json",
        "xml",
        "markdown",
        "txt",
        "ini",
        "config",
        "gitignore",
        "license",
    }
    
    # Also filter web framework noise
    WEB_NOISE = {
        "typescript",
        "javascript",
        "coffeescript",
        "scss",
        "sass",
        "less",
    }
    
    ALL_LOW_SIGNAL = LOW_SIGNAL | WEB_NOISE
    
    filtered = []
    for token in tokens:
        if token.lower() not in ALL_LOW_SIGNAL:
            filtered.append(token)
    
    if len(filtered) < len(tokens):
        logger.debug("Filtered %d low-signal tokens", len(tokens) - len(filtered))
    
    return filtered


def synthesize_topics(tokens: List[str]) -> List[str]:
    """
    Map raw technical tokens into higher-level professional interests.
    
    Converts low-level signals (file types, libraries) into semantic topics
    that make sense in outreach context.
    
    Args:
        tokens: List of filtered tokens
    
    Returns:
        List of synthesized high-level topics
    
    Examples:
        >>> synthesize_topics(["Python", "transformer", "training", "dataset"])
        ['machine learning', 'deep learning', 'AI research', 'python']
        
        >>> synthesize_topics(["React", "Node.js", "MongoDB"])
        ['web development', 'backend engineering']
    """
    tokens_lower = {t.lower() for t in tokens}
    topics = set()
    
    # ── ML/AI Signals ─────────────────────────────────────────────────────
    ml_signals = {"training", "dataset", "model", "classification", "regression"}
    if ml_signals & tokens_lower:
        topics.add("machine learning")
    
    dl_signals = {"cuda", "transformer", "neural", "pytorch", "tensorflow", "keras"}
    if dl_signals & tokens_lower:
        topics.add("deep learning")
    
    nlp_signals = {"nlp", "bert", "gpt", "language model", "tokenizer"}
    if nlp_signals & tokens_lower:
        topics.add("natural language processing")
    
    cv_signals = {"opencv", "yolo", "cnn", "image", "vision"}
    if cv_signals & tokens_lower:
        topics.add("computer vision")
    
    # AI research indicator: Python + Jupyter Notebook
    if {"python", "jupyter notebook"} & tokens_lower:
        topics.add("AI research")
    
    # ── DevOps/Infrastructure ─────────────────────────────────────────────
    devops_signals = {"kubernetes", "docker", "terraform", "ansible", "jenkins"}
    if devops_signals & tokens_lower:
        topics.add("DevOps")
    
    cloud_signals = {"aws", "gcp", "azure", "cloud"}
    if cloud_signals & tokens_lower:
        topics.add("cloud infrastructure")
    
    # ── Web/Backend ───────────────────────────────────────────────────────
    backend_signals = {"api", "rest", "graphql", "microservice", "database"}
    if backend_signals & tokens_lower:
        topics.add("backend engineering")
    
    web_signals = {"react", "vue", "angular", "frontend"}
    if web_signals & tokens_lower:
        topics.add("web development")
    
    # ── Systems Programming ───────────────────────────────────────────────
    systems_signals = {"c++", "rust", "kernel", "embedded"}
    if systems_signals & tokens_lower:
        topics.add("systems programming")
    
    # ── Data Engineering ──────────────────────────────────────────────────
    data_signals = {"spark", "hadoop", "airflow", "etl", "pipeline"}
    if data_signals & tokens_lower:
        topics.add("data engineering")
    
    # ── Fallback: Keep high-signal languages ─────────────────────────────
    HIGH_SIGNAL_LANGS = {
        "python", "c++", "rust", "go", "java", "scala", "kotlin",
        "swift", "r", "julia", "haskell", "ocaml"
    }
    
    for token in tokens_lower:
        if token in HIGH_SIGNAL_LANGS:
            topics.add(token)
    
    result = list(topics)
    
    if result:
        logger.debug("Synthesized topics: %s", result)
    else:
        logger.debug("No topics synthesized from tokens")
    
    return result


def deduplicate_topics(topics: List[str]) -> List[str]:
    """
    Remove redundant topics (e.g., if 'deep learning' exists, remove 'machine learning').
    
    Args:
        topics: List of synthesized topics
    
    Returns:
        Deduplicated list
    """
    topics_set = set(topics)
    
    # Hierarchy rules
    if "deep learning" in topics_set and "machine learning" in topics_set:
        topics_set.remove("machine learning")
    
    if "natural language processing" in topics_set and "AI research" in topics_set:
        topics_set.remove("AI research")
    
    if "computer vision" in topics_set and "AI research" in topics_set:
        topics_set.remove("AI research")
    
    return list(topics_set)
