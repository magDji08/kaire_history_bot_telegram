# Résumé du fichier histoty_bot.py

## Description
- **But :** Bot Telegram ("STORYBOT V3") qui aide à analyser des scripts/épisodes de série et à maintenir une base de données de personnages, arcs, relations et événements.
- **Langue :** français (les réponses et prompts système sont en français).

## Configuration
- **Variables d'environnement :** `BOT_TOKEN`, `GROQ_API_KEY`.
- **Constantes modifiables :** `ALLOWED_ID` (ID Telegram autorisé), `MODEL`, `BASE_DIR`.

## Dépendances
- **Python libs :** `telebot` (pyTelegramBotAPI), `groq` (client Groq), plus stdlib (`os`, `json`, `re`, `threading`, `time`, `datetime`).

## Fonctionnalités principales
- **Gestion de projets** : création (`create_project`) et ouverture (`open_project`) de répertoires sous `projects/` avec fichiers par défaut (`characters.json`, `episodes.json`, `memory.json`).
- **Analyse d'épisodes** : `analyse_episode_worker` en thread, envoie un prompt à l'API Groq pour obtenir un JSON structuré décrivant personnages, relations, thèmes, événements importants, puis met à jour `characters.json` et `memory.json`.
- **Interaction Telegram** : handlers pour commandes (`/start`, `/showrunner`), réception de documents `.txt`, et traitement de messages textuels (création/projet, analyse d'épisode, questions scénaristiques).
- **Appels IA** : deux helpers `ask_text` (format texte libre) et `ask_json` (extraction JSON stricte). Le format JSON renvoyé est nettoyé par `extract_json`.

## Flux de données
- Les épisodes reçus (.txt ou collés) sont traités asynchronement (thread) : on sauvegarde un extrait, on envoie le prompt à l'IA, on fusionne les résultats avec la mémoire du projet et les personnages.
- Données persistées : `characters.json`, `episodes.json`, `memory.json`, et `config.json` (dernier projet).

## Sécurité & limitations
- **Tokens en clair par défaut** : le code fournit des placeholders — remplacer par des variables d'environnement en production.
- **Restriction d'accès** : seul `ALLOWED_ID` peut interagir avec le bot.
- **Taille des prompts/réponses** : le bot tronque et simplifie les données envoyées à l'IA (`chars_light`) pour préserver le contexte.
- **Robustesse JSON** : `extract_json` tente de nettoyer des retours IA mais peut échouer (exceptions gérées sommairement).

## Comment exécuter
1. Exporter `BOT_TOKEN` et `GROQ_API_KEY` ou modifier le fichier pour insérer vos clés.
2. Installer les dépendances (ex. `pip install pyTelegramBotAPI groq` si disponibles).
3. Lancer : `python histoty_bot.py` — le bot démarre en mode polling.

## Recommandations
- Ne pas garder de tokens en dur dans le dépôt.
- Gérer les erreurs réseau/IA plus finement (retries, backoff).
- Vérifier la robustesse de `extract_json` et ajouter des logs/alertes pour échecs d'extraction.
- Ajouter des tests unitaires pour `add_or_update_char`, `extract_json`, et le pipeline d'analyse.

---
Fichier source : histoty_bot.py
