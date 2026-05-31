import os
import json
import re
import html as _html
import threading
import time
from datetime import datetime
import telebot
from telebot import types, util
from groq import Groq
from dotenv import load_dotenv

# =========================================================
# CONFIG
# =========================================================
load_dotenv()

TOKEN = os.getenv("BOT_TOKEN") or "TON_TOKEN_ICI"
GROQ_API_KEY = os.getenv("GROQ_API_KEY") or "TA_CLE_GROQ_ICI"

# Lecture de l'ID autorisé depuis l'environnement (optionnel)
_allowed = os.getenv("ALLOWED_ID")
try:
    ALLOWED_ID = int(_allowed) if _allowed else 123456789  # ⚠️ REMPLACE PAR TON ID TELEGRAM
except ValueError:
    ALLOWED_ID = 123456789

MODEL = os.getenv("MODEL") or "openai/gpt-oss-20b"
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL") or "openai/gpt-oss-20b"
BASE_DIR = "projects"

bot = telebot.TeleBot(TOKEN)
client = Groq(api_key=GROQ_API_KEY)
lock = threading.Lock()

current_project = None
pending_analysis = {}

# =========================================================
# SYSTEM PROMPT
# =========================================================

SYSTEM_PROMPT = """
Tu es un showrunner expert Netflix.
Tu analyses les personnages, arcs narratifs, relations, conflits, secrets, cohérence, thèmes et évolutions émotionnelles.
Tu réponds toujours de manière précise, constructive et professionnelle en français.
"""

# =========================================================
# UTILITAIRES
# =========================================================

def clean_name(name):
    return re.sub(r'[^\w\s-]', '', name).strip()

def jload(path):
    if not os.path.exists(path):
        return {}
    with open(path, "r", encoding="utf8") as f:
        return json.load(f)

def jsave(path, data):
    with lock:
        with open(path, "w", encoding="utf8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

def proj_path():
    global current_project
    if not current_project:
        return None
    return os.path.join(BASE_DIR, current_project)

def ensure_project_files(path):
    defaults = {
        "characters.json": {},
        "episodes.json": {},
        "memory.json": {
            "resume_global": "",
            "themes": [],
            "relations": [],
            "arcs": [],
            "evenements_importants": []
        }
    }
    for file, data in defaults.items():
        fpath = os.path.join(path, file)
        if not os.path.exists(fpath):
            jsave(fpath, data)

def smart_reply(message, text):
    def _normalize(t: str) -> str:
        # Convert HTML line breaks to newlines
        t = re.sub(r"<br\s*/?>", "\n", t, flags=re.IGNORECASE)
        # Remove any other HTML tags
        t = re.sub(r"<[^>]+>", "", t)
        # Unescape HTML entities
        t = _html.unescape(t)
        # Remove code blocks and inline code
        t = re.sub(r"```.*?```", "", t, flags=re.DOTALL)
        t = t.replace('`', '')
        # Remove asterisks used for bold/italic
        t = t.replace('*', '')
        # Replace table pipes with dashes for readability
        t = t.replace('|', ' - ')
        # Collapse excessive blank lines
        t = re.sub(r"\n{3,}", "\n\n", t)
        # Trim trailing spaces on lines
        lines = [ln.rstrip() for ln in t.splitlines()]
        # Strip leading/trailing blank lines
        while lines and lines[0] == "":
            lines.pop(0)
        while lines and lines[-1] == "":
            lines.pop()
        return "\n".join(lines)

    text = _normalize(text)
    if len(text) < 4096:
        bot.reply_to(message, text)
        return
    for seg in util.smart_split(text, chars_per_string=4000):
        bot.reply_to(message, seg)

def check_project(m):
    if not current_project:
        bot.reply_to(m, "⚠️ Aucun projet actif. Utilisez Ouvrir projet: [Nom] ou Nouveau projet: [Nom].")
        return False
    return True

# =========================================================
# NETTOYAGE JSON
# =========================================================

def extract_json(text):
    # Nettoyage des balises Markdown courantes envoyées par l'IA
    text = text.replace("```json", "").replace("```", "").strip()
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("JSON introuvable")
    raw = match.group(0)
    raw = re.sub(r",\s*}", "}", raw)
    raw = re.sub(r",\s*]", "]", raw)
    return json.loads(raw)

# =========================================================
# ENGINS IA (Séparation Texte et JSON)
# =========================================================

def ask_text(prompt, system_prompt=None):
    """Pour les discussions libres et les audits (Format Texte Fluide)"""
    s = system_prompt or SYSTEM_PROMPT
    model_to_try = MODEL
    try:
        r = client.chat.completions.create(
            model=model_to_try,
            temperature=0.4,
            max_tokens=4000,
            messages=[
                {"role": "system", "content": s},
                {"role": "user", "content": prompt}
            ]
        )
        return r.choices[0].message.content
    except Exception as e:
        err = str(e)
        if ("model_not_found" in err) or ("does not exist" in err) or ("404" in err):
            if model_to_try != DEFAULT_MODEL:
                try:
                    r = client.chat.completions.create(
                        model=DEFAULT_MODEL,
                        temperature=0.4,
                        max_tokens=4000,
                        messages=[
                            {"role": "system", "content": s},
                            {"role": "user", "content": prompt}
                        ]
                    )
                    return (
                        "⚠️ Modèle demandé introuvable — utilisation du modèle de secours.\n\n" +
                        r.choices[0].message.content
                    )
                except Exception as e2:
                    return f"❌ Erreur de communication IA (fallback échoué) : {e2}"
        return f"❌ Erreur de communication IA : {e}"

def ask_json(prompt, system_prompt=None):
    """Pour l'extraction stricte (Format JSON Forcé)"""
    s = system_prompt or SYSTEM_PROMPT
    model_to_try = MODEL
    try:
        r = client.chat.completions.create(
            model=model_to_try,
            temperature=0.1,
            max_tokens=4000,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": s + " Tu dois impérativement générer un objet JSON valide."},
                {"role": "user", "content": prompt}
            ]
        )
        return extract_json(r.choices[0].message.content)
    except Exception as e:
        err = str(e)
        if ("model_not_found" in err) or ("does not exist" in err) or ("404" in err):
            if model_to_try != DEFAULT_MODEL:
                try:
                    r = client.chat.completions.create(
                        model=DEFAULT_MODEL,
                        temperature=0.1,
                        max_tokens=4000,
                        response_format={"type": "json_object"},
                        messages=[
                            {"role": "system", "content": s + " Tu dois impérativement générer un objet JSON valide."},
                            {"role": "user", "content": prompt}
                        ]
                    )
                    return extract_json(r.choices[0].message.content)
                except Exception as e2:
                    print(f"Erreur d'extraction JSON (fallback échoué) : {e2}")
                    return None
        print(f"Erreur d'extraction JSON : {e}")
        return None

# =========================================================
# PROJETS
# =========================================================

def create_project(name):
    global current_project
    safe = clean_name(name)
    if not safe:
        return "❌ Nom invalide."
    path = os.path.join(BASE_DIR, safe)
    os.makedirs(path, exist_ok=True)
    ensure_project_files(path)
    current_project = safe
    jsave("config.json", {"last_project": safe})
    return f"✅ Projet {safe} créé et configuré."

def open_project(name):
    global current_project
    safe = clean_name(name)
    path = os.path.join(BASE_DIR, safe)
    if not os.path.exists(path):
        return "❌ Projet introuvable."
    current_project = safe
    jsave("config.json", {"last_project": safe})
    return f"📂 Projet {safe} chargé avec succès."

# =========================================================
# BASE DE DONNÉES
# =========================================================

def get_memory():
    path = proj_path()
    return jload(os.path.join(path, "memory.json")) if path else {}

def save_memory(mem):
    path = proj_path()
    if path: jsave(os.path.join(path, "memory.json"), mem)

def get_chars():
    path = proj_path()
    return jload(os.path.join(path, "characters.json")) if path else {}

def save_chars(chars):
    path = proj_path()
    if path: jsave(os.path.join(path, "characters.json"), chars)

def add_or_update_char(chars, new_char, ep):
    name = new_char.get("nom")
    if not name:
        return
    if name not in chars:
        chars[name] = {
            "description": new_char.get("description", ""),
            "traits": [],
            "actions": [],
            "secrets": [],
            "relations": [],
            "timeline": []
        }
    
    for field in ["traits", "actions", "secrets"]:
        for item in new_char.get(field, []):
            if item not in chars[name][field]:
                chars[name][field].append(item)
                
    for rel in new_char.get("relations", []):
        if rel not in chars[name]["relations"]:
            chars[name]["relations"].append(rel)
            
    for evo in new_char.get("evolution", []):
        chars[name]["timeline"].append({
            "episode": ep,
            "change": evo
        })

# =========================================================
# PIPELINE D'ANALYSE
# =========================================================

def analyse_episode_worker(message, title, text):
    """S'exécute dans un thread séparé pour ne pas bloquer le bot"""
    path = proj_path()
    eps = jload(os.path.join(path, "episodes.json"))
    eps[title] = {
        "date": datetime.now().isoformat(),
        "resume_extrait": text[:500]
    }
    jsave(os.path.join(path, "episodes.json"), eps)
    
    memory = get_memory()
    chars = get_chars()
    
    prompt = f"""
    ANALYSE CE SCRIPT MAJ : {title}.
    
    CONTEXTE GLOBAL SERIE :
    {json.dumps(memory, ensure_ascii=False)}
    
    CASTING ACTUEL :
    {json.dumps(chars, ensure_ascii=False)}
    
    SCRIPT DE L'ÉPISODE :
    {text[:20000]}
    
    RETOURNE UN OBJET JSON STRICT AVEC CETTE STRUCTURE :
    {{
      "personnages": [
        {{
          "nom": "Nom Complet",
          "description": "Nouvelle description ou mise à jour",
          "traits": ["trait1", "trait2"],
          "actions": ["action clé dans cet épisode"],
          "secrets": ["secret révélé ou sous-entendu"],
          "relations": ["relation textuelle avec un autre perso"],
          "evolution": ["changement psychologique ou de statut"]
        }}
      ],
      "relations": [
        {{"source": "Nom1", "target": "Nom2", "type": "alliance/conflit/secret"}}
      ],
      "themes": ["Thème 1", "Thème 2"],
      "evenements_importants": ["Événement majeur 1"]
    }}
    """
    
    bot.send_chat_action(message.chat.id, 'typing')
    data = ask_json(prompt)
    
    if not data:
        bot.reply_to(message, "❌ L'analyse structurelle a échoué (Erreur de parsing JSON de l'IA).")
        return
        
    project_chars = get_chars()
    for p in data.get("personnages", []):
        add_or_update_char(project_chars, p, title)
    save_chars(project_chars)
    
    # Fusion des listes de la mémoire globale
    memory["themes"] = list(set(memory.get("themes", []) + data.get("themes", [])))
    memory["relations"].extend(data.get("relations", []))
    memory["evenements_importants"].extend(data.get("evenements_importants", []))
    memory["resume_global"] += f"\n- Épisode '{title}' traité avec succès."
    save_memory(memory)
    
    bot.reply_to(
        message,
        f"✅ Analyse de l'épisode '{title}' terminée.\n"
        f"👥 {len(data.get('personnages', []))} personnage(s) traité(s) ou mis à jour."
    )

# =========================================================
# HANDLERS COMMANDES
# =========================================================

@bot.message_handler(commands=["start"])
def start(m):
    if m.from_user.id != ALLOWED_ID: return
    bot.reply_to(m, "🎬 STORYBOT V3 (Pro Max Edition) prêt.\n\n"
                    "👉 Nouveau projet: [Nom]\n"
                    "👉 Ouvrir projet: [Nom]\n"
                    "👉 Analyse épisode: [Titre]\n"
                    "👉 /showrunner pour l'audit\n"
                    "👉 Posez vos questions directement par texte.")

@bot.message_handler(commands=["showrunner"])
def showrunner(m):
    if m.from_user.id != ALLOWED_ID: return
    if not check_project(m): return
    
    bot.send_chat_action(m.chat.id, 'typing')
    memory = get_memory()
    prompt = f"""
    Effectue un audit complet de la série en cours à partir de la mémoire globale de production.

    MEMOIRE : {json.dumps(memory, ensure_ascii=False)}

    Fournis un rapport détaillé incluant :
    1. Les incohérences narratives potentielles.
    2. Les arcs narratifs laissés de côté ou abandonnés.
    3. Les opportunités de twists basées sur les secrets enregistrés.

    IMPORTANT — FORMAT DE RÉPONSE :
    Réponds en français, en format simple, lisible et sans astérisques ni backticks.
    Structure la réponse avec les sections suivantes (titre clair puis contenu) :

    Synopsis
    - Une phrase résumant l'idée principale.

    Personnages (liste)
    - Nom — Rôle, motivations principales, arc proposé (2-3 phrases).

    Genre et ton
    - Genre principal et tonalité recommandée.

    Cadre
    - Époque, lieu, contexte social/historique.

    Éléments de différenciation
    - Ce qui rend la série unique (points clés).

    Objectifs narratifs
    - Thèmes et messages à explorer.

    Incohérences et risques
    - Liste courte d'incohérences potentielles et corrections proposées.

    Recommandations (priorisées)
    - Actions concrètes (3-6 items) pour améliorer arcs, secrets et cohérence.

    Termine par un bref résumé (1 phrase) et propose 2 questions ouvertes au scénariste.
    Ne fournis pas de JSON, livre le contenu en texte simple, clair et lisible.
    """
    rep = ask_text(prompt)
    smart_reply(m, rep)

# Fichiers textes directs (.txt)
@bot.message_handler(content_types=['document'])
def handle_docs(m):
    if m.from_user.id != ALLOWED_ID: return
    if not check_project(m): return
    
    if m.document.file_name.endswith('.txt'):
        file_info = bot.get_file(m.document.file_id)
        downloaded_file = bot.download_file(file_info.file_path)
        text = downloaded_file.decode('utf-8', errors='replace')
        
        bot.reply_to(m, f"📥 Fichier reçu. Lancement du processus d'analyse pour : {m.document.file_name}")
        threading.Thread(target=analyse_episode_worker, args=(m, m.document.file_name, text)).start()
    else:
        bot.reply_to(m, "❌ Veuillez envoyer uniquement un fichier au format .txt.")

@bot.message_handler(func=lambda m: True)
def main(m):
    if m.from_user.id != ALLOWED_ID: return
    t = m.text.strip()
    
    # --- COMMANDES TEXTUELLES : PROJETS ---
    if t.lower().startswith("nouveau projet:"):
        name = t.split(":")[1].strip()
        bot.reply_to(m, create_project(name))
        return
        
    if t.lower().startswith("ouvrir projet:"):
        name = t.split(":")[1].strip()
        bot.reply_to(m, open_project(name))
        return
        
    # --- COMMANDES TEXTUELLES : ANALYSE ---
    if t.lower().startswith("analyse épisode:"):
        if not check_project(m): return
        title = t.split(":")[1].strip()
        msg = bot.reply_to(m, f"📄 Copiez-collez maintenant le texte complet de l'épisode : {title}")
        bot.register_next_step_handler(msg, lambda m2: threading.Thread(target=analyse_episode_worker, args=(m2, title, m2.text)).start())
        return
        
    # --- CHAT CONTEXTUEL (Exécution par défaut) ---
    bot.send_chat_action(m.chat.id, 'typing')

    if current_project:
        memory = get_memory()
        chars = get_chars()
        # Allégement drastique des structures de données transmises pour préserver la mémoire de contexte
        chars_light = {k: {"desc": v.get("description"), "secrets": v.get("secrets")} for k, v in chars.items()}
        prompt = f"""
        PROJET : {current_project}
        MEMOIRE COURANTE : {json.dumps(memory, ensure_ascii=False)}
        CASTING : {json.dumps(chars_light, ensure_ascii=False)}

        QUESTION DU SCÉNARISTE : {t}
        """
        rep = ask_text(prompt)
    else:
        # Aucun projet actif -> discussion libre avec le LLM par défaut
        rep = ask_text(t)

    smart_reply(m, rep)

# =========================================================
# INITIALISATION
# =========================================================

def init_bot():
    os.makedirs(BASE_DIR, exist_ok=True)
    global current_project
    if os.path.exists("config.json"):
        cfg = jload("config.json")
        current_project = cfg.get("last_project")
        if current_project:
            path = os.path.join(BASE_DIR, current_project)
            if os.path.exists(path):
                ensure_project_files(path)
            else:
                current_project = None

if __name__ == "__main__":
    init_bot()
    print(f"🎬 STORYBOT V3 connecté. Projet actif par défaut : {current_project or 'Aucun'}")
    bot.infinity_polling()