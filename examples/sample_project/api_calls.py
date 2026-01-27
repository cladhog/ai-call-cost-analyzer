import openai
from anthropic import Anthropic

# Expensive model usage
def chat_with_gpt4(prompt: str) -> str:
    """This uses expensive GPT-4 when cheaper model would work"""
    client = openai.OpenAI()

    response = client.chat.completions.create(
        model="gpt-4",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.7,
    )

    return response.choices[0].message.content


def simple_query(question: str) -> str:
    """Simple query that doesn't need GPT-4"""
    client = openai.OpenAI()

    # Could use gpt-3.5-turbo instead
    response = client.chat.completions.create(
        model="gpt-4-turbo",
        messages=[
            {"role": "user", "content": question}
        ],
    )

    return response.choices[0].message.content


def get_weather(city: str) -> str:
    """Gets weather information - called multiple times without caching"""
    client = openai.OpenAI()

    # Redundant API call pattern
    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "You provide weather information."},
            {"role": "user", "content": f"What's the weather in {city}?"}
        ],
    )

    return response.choices[0].message.content


def another_weather_call(city: str) -> str:
    """Similar weather call - should use caching"""
    client = openai.OpenAI()

    response = client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "You provide weather information."},
            {"role": "user", "content": f"Tell me about weather in {city}"}
        ],
    )

    return response.choices[0].message.content


def analyze_with_claude(text: str) -> str:
    """Uses Anthropic Claude"""
    client = Anthropic()

    message = client.messages.create(
        model="claude-3-opus-20240229",
        max_tokens=1024,
        messages=[
            {"role": "user", "content": text}
        ]
    )

    return message.content[0].text


def simple_claude_query(question: str) -> str:
    """Simple query that could use cheaper model"""
    client = Anthropic()

    # Could use claude-3-haiku instead
    message = client.messages.create(
        model="claude-3-opus-20240229",
        max_tokens=512,
        messages=[
            {"role": "user", "content": question}
        ]
    )

    return message.content[0].text
