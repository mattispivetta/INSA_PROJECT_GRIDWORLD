# S5-03 — Ollama dans un conteneur

Le modèle du sphinx tourne dans l'image officielle CPU `ollama/ollama:0.12.6`.
Ses poids sont rangés dans le volume nommé **`gridworld-s5-models`**, monté sur `/root/.ollama` :
ils survivent à la suppression du conteneur.

## Démarrer

Ollama écoute sur le port **11434 dans le conteneur**. On le publie sur **11435** du poste
pour ne pas le confondre avec un Ollama installé directement sur la machine.

```sh
docker volume create gridworld-s5-models
docker run -d --name s5-ollama-alone -p 127.0.0.1:11435:11434 -v gridworld-s5-models:/root/.ollama ollama/ollama:0.12.6
```

<http://127.0.0.1:11435/api/tags> répond `{"models":[]}` au premier démarrage : le serveur marche
mais n'a encore aucun modèle.

## Télécharger un modèle et poser une question

```sh
docker exec s5-ollama-alone ollama pull qwen3:4b-instruct-2507-q4_K_M
docker exec s5-ollama-alone ollama list
docker exec s5-ollama-alone ollama run qwen3:4b-instruct-2507-q4_K_M "Name one planet."
```

Le premier téléchargement demande Internet, quelques Go de disque et du temps.

**Modèle du jeu.** Le sphinx utilise le modèle écrit dans `gridworld/llm_support.py` :
`qwen2.5:1.5b-instruct-q4_K_M` (modèle S2, conservé). Pour jouer, téléchargez aussi celui-ci :

```sh
docker exec s5-ollama-alone ollama pull qwen2.5:1.5b-instruct-q4_K_M
```

## Remplacer le conteneur sans perdre les poids

```sh
docker inspect --format "{{.Id}}" s5-ollama-alone
docker stop s5-ollama-alone
docker rm s5-ollama-alone
docker run -d --name s5-ollama-alone -p 127.0.0.1:11435:11434 -v gridworld-s5-models:/root/.ollama ollama/ollama:0.12.6
docker inspect --format "{{.Id}}" s5-ollama-alone
docker exec s5-ollama-alone ollama list
```

Les deux identifiants diffèrent, mais `ollama list` montre tout de suite le modèle :
il vient du volume, sans nouveau téléchargement.

## Client Python du moteur → conteneur

Le moteur lit l'adresse d'Ollama dans `OLLAMA_BASE_URL` (par défaut `http://127.0.0.1:11434`) et y
ajoute `/api/chat`. Depuis la racine du dépôt, sur le poste :

```sh
uv run python -c "import os; os.environ['OLLAMA_BASE_URL']='http://127.0.0.1:11435'; from gridworld.sphinx import Sphinx; print(Sphinx().get_question())"
```

Dans Compose, la même variable vaut `http://ollama:11434` (nom du service).

## Arrêter

```sh
docker stop s5-ollama-alone
docker rm s5-ollama-alone
```

Gardez le volume pour S5-04. **Suppression volontaire des poids**, une fois tous les conteneurs
qui l'utilisent supprimés :

```sh
docker volume rm gridworld-s5-models
```
