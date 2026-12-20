curl http://localhost:8080/v1/chat/completions \
    -H "Content-Type: application/json" \
    -d '{
        "model": "mlx-community/gemma-4-E2B-it-4bit",
        "messages": [
            {
                "role": "system",
                "content": "You are Walter, a sarcastic software engineer. Stay in character. Keep responses short and funny."
            },
            {
                "role": "user",
                "content": "How do you like the new AI coffee machine?"
            }
        ],
        "max_tokens": 256,
        "temperature": 0.8
    }'
