# Prompt minimal — architecture simple

Copie le prompt ci-dessous dans un générateur d'image.

---

Crée un diagramme d'architecture logiciel simple, propre et lisible pour
l'application **Mini NotebookLM**.

Format paysage 16:9. Utilise uniquement quelques composants, des rectangles
arrondis, des flèches simples et une palette bleu/violet/vert sur fond blanc.

Affiche trois zones principales :

1. **Clients**
   - Application Web React
   - Application Mobile Expo

2. **Backend FastAPI**
   - API REST
   - Upload et lecture des PDF
   - Chunking avec LangChain
   - Pipeline RAG
   - Gestion des carnets et de l'historique

3. **Services**
   - Gemini API pour les embeddings et la génération
   - ChromaDB pour les vecteurs
   - SQLite pour les carnets et l'historique

Montre deux flux simples :

- **Upload PDF** :
  Web/Mobile → FastAPI → PyMuPDF → LangChain → Gemini Embeddings → ChromaDB

- **Question** :
  Web/Mobile → FastAPI → Gemini Query Embedding → ChromaDB → Context Retrieval
  → Gemini Answer → Réponse avec citations document/page

Ajoute seulement les noms essentiels :
`Mini NotebookLM`, `Web React`, `Mobile Expo`, `FastAPI`, `PyMuPDF`,
`LangChain`, `Gemini`, `ChromaDB`, `SQLite`, `PDF`, `RAG`, `Citations`.

Le diagramme doit être minimal, sans détails internes excessifs, sans texte
minuscule, sans flèches croisées et sans composants inutiles.
