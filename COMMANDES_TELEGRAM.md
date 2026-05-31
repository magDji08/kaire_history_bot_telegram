# Commandes Telegram pour StoryBot

Ce fichier liste les commandes et usages pris en charge par le bot `histoty_bot.py`.

## Restrictions
- Le bot vérifie `ALLOWED_ID` (ID Telegram) pour restreindre l'accès. Configure `ALLOWED_ID` dans le fichier `.env`.

## Commandes disponibles

- **/start**
  - Démarre la présentation du bot. Exemple : envoyez `/start`.

- **Nouveau projet: [Nom]**
  - Crée un nouveau projet de travail.
  - Exemple : `Nouveau projet: MaSérie`

- **Ouvrir projet: [Nom]**
  - Ouvre un projet existant (charge la mémoire et fichiers du projet).
  - Exemple : `Ouvrir projet: MaSérie`

- **Analyse épisode: [Titre]**
  - Lance le flux d'analyse d'un épisode. Le bot vous demandera ensuite de coller le texte complet de l'épisode.
  - Exemple : `Analyse épisode: Episode 01`

- **/showrunner**
  - Demande un audit narratif complet basé sur la mémoire globale du projet.

- **Envoi de fichier `.txt` (document)**
  - Envoyez un fichier texte en tant que document (format `.txt`) pour que le bot le télécharge et lance l'analyse automatique.
  - Le bot refuse les autres types de document.

- **Questions libre / Chat contextuel**
  - Envoyez du texte normal (questions ou demandes). Le bot répondra en utilisant la mémoire et le casting du projet courant.

## Notes d'administration & exécution

- Fichier d'environnement : configurez vos clés dans ` .env` (ne pas commiter) :
  - `BOT_TOKEN=...` (token fourni par BotFather)
  - `GROQ_API_KEY=...` (clé API Groq)
  - `ALLOWED_ID=...` (ID Telegram autorisé)

- Démarrer localement (venv activé) :

```bash
# activer l'environnement (Windows PowerShell)
.\venv\Scripts\Activate.ps1
# installer si nécessaire
pip install -r requirements.txt
# lancer le bot
python histoty_bot.py
```

- Si le token a été exposé publiquement, régénérez le token via BotFather immédiatement.

## Comportement des réponses
- Les réponses longues sont découpées automatiquement.

---
Fichier généré automatiquement. Mettre à jour selon l'évolution des commandes du bot.
