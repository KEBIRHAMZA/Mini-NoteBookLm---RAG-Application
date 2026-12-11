# Démarrer l'application

Ouvrir trois terminaux PowerShell dans le dossier du projet :

```powershell
cd D:\MQL\S3\AI\RAG-lm
```

Le backend doit rester démarré pendant l'utilisation du web ou du mobile.

## 1. Backend (terminal 1)

### Première installation

```powershell
cd D:\MQL\S3\AI\RAG-lm\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Ouvrir `backend\.env` et remplacer `GEMINI_API_KEY` par votre clé Gemini.
Gardez cette clé privée : elle ne doit pas être copiée dans le web ou le mobile.
Ne recopiez pas `.env.example` si le fichier `.env` existe déjà.

Le fichier contient aussi `USE_LANGCHAIN_CHUNKING=true`. Cette option active
LangChain pour le découpage des PDF et la conservation des pages sources.
Conservez `true` pour utiliser LangChain ; passez à `false` pour revenir au
decoupage natif sans modifier les autres fonctionnalités.

### Démarrer l'API

Pour le web sur ce PC et l'application Expo sur un téléphone connecté au même
Wi-Fi :

```powershell
cd D:\MQL\S3\AI\RAG-lm\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Vérifier que l'API répond dans le navigateur :
<http://127.0.0.1:8000/api/health>. La réponse attendue est
`{"status":"ok"}`. La documentation interactive est sur
<http://127.0.0.1:8000/docs>.

## 2. Web (terminal 2)

### Première installation

```powershell
cd D:\MQL\S3\AI\RAG-lm\web
npm install
Copy-Item .env.example .env
```

### Démarrer

```powershell
npm run dev
```

Ouvrir l'adresse affichée par Vite, généralement
<http://localhost:5173>. Le web sur le PC utilise par défaut le backend à
`http://localhost:8000/api`.

## 3. Mobile avec Expo (terminal 3)

### Première installation

```powershell
cd D:\MQL\S3\AI\RAG-lm\mobile
npm install
Copy-Item .env.example .env
```

### Démarrer sur un téléphone physique

1. Connecter le téléphone et le PC au même réseau Wi-Fi.
2. Trouver l'adresse IPv4 actuelle du PC en exécutant `ipconfig`. Repérer
   **Adresse IPv4** sous l'adaptateur Wi-Fi actif, par exemple `192.168.1.25`.
3. Modifier `mobile\.env` et remplacer la valeur par l'adresse trouvée :

   ```dotenv
   EXPO_PUBLIC_API_BASE_URL=http://192.168.1.25:8000/api
   ```

4. Démarrer Expo :

   ```powershell
   cd D:\MQL\S3\AI\RAG-lm\mobile
   npm run start -- --lan
   ```

5. Scanner le QR code avec Expo Go. Si Expo ne se connecte pas, vérifier que
   le téléphone est sur le même Wi-Fi, puis redémarrer Expo après avoir changé
   `.env`.

## Si le Wi-Fi a changé

Un changement de réseau peut modifier l'adresse IPv4 du PC. Si le mobile affiche
**Network Error** :

1. Reconnecter le PC et le téléphone au nouveau Wi-Fi.
2. Sur le PC, exécuter `ipconfig` et trouver la nouvelle **Adresse IPv4** de
   l'adaptateur Wi-Fi connecté.
3. Mettre à jour `EXPO_PUBLIC_API_BASE_URL` dans `mobile\.env` :

   ```dotenv
   EXPO_PUBLIC_API_BASE_URL=http://NOUVELLE-ADRESSE-IP:8000/api
   ```

   Exemple : `EXPO_PUBLIC_API_BASE_URL=http://192.168.0.42:8000/api`.
4. Redémarrer Expo (`Ctrl+C`, puis `npm run start -- --lan`). Garder le backend
   lancé avec `--host 0.0.0.0`.
5. Depuis le navigateur du téléphone, ouvrir
   `http://NOUVELLE-ADRESSE-IP:8000/api/health`. Si cette adresse ne répond
   pas, autoriser Python ou le port 8000 sur le réseau **privé** dans le
   pare-feu Windows. Ne désactivez pas le pare-feu.

Pour un émulateur Android, l'adresse par défaut `http://10.0.2.2:8000/api`
convient généralement et ne doit pas être remplacée par l'IP Wi-Fi. Pour le
web ouvert sur le PC, conservez l'adresse `localhost` par défaut.


mobile : npm run start -- --clear 
web : npm run dev
backend : .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0