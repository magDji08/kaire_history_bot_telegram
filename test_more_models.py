import os
import time
from groq import Groq
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    print("GROQ_API_KEY not set in environment. Set it in .env or your shell and re-run.")
    exit(1)

client = Groq(api_key=API_KEY)

candidates = [
    'qwen-3-32b', 'owen-3-32b', 'llama-4-scout',
    'Qwen 3 32B', 'Owen 3 32B'
]

prompt = "Bonjour"

for m in candidates:
    print('\n---')
    print(f'Testing model: {m}')
    try:
        r = client.chat.completions.create(
            model=m,
            temperature=0.0,
            max_tokens=5,
            messages=[{"role": "user", "content": prompt}]
        )
        print('OK — response snippet:', getattr(r.choices[0].message, 'content', str(r)))
    except Exception as e:
        print('ERROR —', e)
    time.sleep(0.5)

print('\nDone.')
