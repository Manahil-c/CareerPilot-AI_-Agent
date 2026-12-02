from ollama import chat


MODEL_NAME = "qwen2.5:3b"


def ask_ai(question: str) -> str:
    response = chat(
        model=MODEL_NAME,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are CareerPilot AI, an assistant "
                    "specializing in technology careers, "
                    "Cloud, DevOps, SRE, and AI engineering."
                ),
            },
            {
                "role": "user",
                "content": question,
            },
        ],
    )

    return response.message.content or ""