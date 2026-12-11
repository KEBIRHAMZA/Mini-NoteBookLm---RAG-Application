# Mini NotebookLM

Mini NotebookLM est une application académique qui aide les étudiants à
organiser leurs documents de cours et à poser des questions sur leur contenu.

L'utilisateur crée des carnets, ajoute des fichiers PDF, puis pose des
questions. Les réponses sont générées uniquement à partir des documents du
carnet sélectionné et affichent les citations du document et de la page.

## Architecture générale

Le projet est composé de trois parties qui communiquent avec la même API :

### Image d'architecture

![Architecture de Mini NotebookLM](Docs/architechture.png)

### Application Web

- Développée avec React, TypeScript, Vite et Tailwind CSS.
- Permet de créer des carnets, uploader des PDF et discuter avec les documents.
- Envoie les requêtes au backend avec Axios.

### Application Mobile

- Développée avec React Native, Expo et Expo Router.
- Propose les mêmes fonctions principales que le web.
- Utilise le même backend FastAPI.

### Backend FastAPI

- Reçoit les requêtes du web et du mobile.
- Gère les carnets, les documents, le chat et l'historique.
- Extrait le texte des PDF page par page.
- Découpe les textes en chunks avec LangChain ou le chunking natif.
- Génère les embeddings avec Gemini.
- Stocke les vecteurs et leurs métadonnées dans ChromaDB.
- Recherche les passages pertinents avant de générer une réponse.
- Stocke les carnets et l'historique dans SQLite.

## Flux RAG simple

1. L'utilisateur upload un PDF depuis le web ou le mobile.
2. FastAPI extrait le texte page par page.
3. Le texte est découpé en chunks.
4. Gemini crée les embeddings des chunks.
5. Les embeddings sont enregistrés dans ChromaDB.
6. L'utilisateur pose une question.
7. Gemini transforme la question en embedding.
8. ChromaDB retrouve les passages les plus proches.
9. FastAPI envoie ces passages à Gemini avec une consigne stricte.
10. Gemini produit une réponse fondée sur les documents.
11. La réponse affiche les citations avec le nom du document et la page.

## Fonctionnalités principales

- Créer, renommer et supprimer des carnets.
- Ajouter et supprimer des PDF.
- Consulter les documents d'un carnet.
- Poser des questions sur les documents.
- Poser des questions de suivi.
- Afficher une réponse avec citations.
- Conserver l'historique des conversations.
- Refuser une réponse lorsque les documents ne contiennent pas l'information.

## Diagrammes

### Diagramme de classes

![Diagramme de classes](Docs/ClassDiagram.png)

### Diagramme de cas d'utilisation

![Diagramme de cas d'utilisation](Docs/usecase.png)

## Technologies

| Partie | Technologies |
|---|---|
| Web | React, TypeScript, Vite, Tailwind CSS, Axios |
| Mobile | React Native, Expo, Expo Router, TypeScript |
| Backend | Python, FastAPI |
| Découpage | LangChain ou chunking Python natif |
| IA | Google Gemini |
| Recherche vectorielle | ChromaDB |
| Historique | SQLite |

## Structure du projet

```text
RAG-lm/
├── backend/       API FastAPI, RAG et stockage
├── web/           Application React
├── mobile/        Application React Native avec Expo
├── Docs/          Images d'architecture et de diagrammes
├── DEMARRAGE.md   Instructions de démarrage
└── README.md
```
