import os
import time
from groq import Groq

API_KEY = os.getenv("GROQ_API_KEY")
if not API_KEY:
    print("GROQ_API_KEY not set in environment. Set it in .env or your shell and re-run.")
    exit(1)

client = Groq(api_key=API_KEY)

candidates = [
    'gpt-oss-120b', 'gpt-oss-20b',
    'GPT OSS 120B', 'GPT OSS 20B',
    'gpt_oss_120b', 'gpt_oss_20b',
    'gpt-oss-120B', 'gpt-oss-20B'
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

print("\nDone. Interprète les erreurs : \"model_not_found\" signifie soit un identifiant invalide soit absence d'accès.")
