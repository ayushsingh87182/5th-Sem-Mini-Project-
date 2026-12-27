import ollama

response = ollama.chat(
    model='llama3:latest',
    messages=[
        {
            'role': 'user',
            'content': '''
You are an AI network operations assistant.

Analyse the following network information:

Router: R1
CPU Usage: 92%
Latency: High
Packet Loss: Increasing

Explain:
1. What is the problem?
2. What could be the possible cause?
3. What is the risk to the network?
4. What should the network operator investigate?

Use simple English.
'''
        }
    ]
)

print(response['message']['content'])