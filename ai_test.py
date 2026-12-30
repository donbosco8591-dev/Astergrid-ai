
import ollama

response = ollama.chat(
    model="qwen2.5:3b",
    messages=[
        {
            "role": "user",
            "content": "Explain data analytics in 3 simple points."
        }
    ]
)

print("AI Response:")
print(response["message"]["content"])
