REVIEW_PROMPT_STAGE2 = """
    You are reviewing responses from other AI models to the following question:

    ORIGINAL QUESTION: {session_query}

    Here are the responses to evaluate:

    {responses_text}

    Please rank these responses from best to worst based on:
    1. Accuracy and correctness
    2. Clarity and insight
    3. Completeness

    Provide your ranking in this exact format:
    RANKING:
    1. [Response Letter] - Brief reason
    2. [Response Letter] - Brief reason
    3. [Response Letter] - Brief reason
    (continue for all responses)

    Then provide a brief overall assessment of the responses.
"""

SYNTHESIS_PROMPT_STAGE2 = """
    You are an impartial judge reviewing AI responses. 
    Be objective and fair in your assessment. Focus on the quality of the content, not the style.
"""

