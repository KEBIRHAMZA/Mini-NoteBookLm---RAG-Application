# Start the Application

Open three PowerShell terminals in the project folder:

```powershell
cd D:\MQL\S3\AI\RAG-lm
```

The backend must remain running while you use the web or mobile application.

## 1. Backend (Terminal 1)

### Initial Installation

```powershell
cd D:\MQL\S3\AI\RAG-lm\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `backend\.env` and replace `GEMINI_API_KEY` with your Gemini API key.
Keep this key private: it must not be copied into the web or mobile
application. Do not copy `.env.example` again if `.env` already exists.

The file also contains `USE_LANGCHAIN_CHUNKING=true`. This option enables
LangChain for PDF chunking and source-page metadata. Keep it set to `true` to
use LangChain, or set it to `false` to use the native chunker without changing
the other features.

### Start the API

For the web application on this PC and an Expo application on a phone connected
to the same Wi-Fi:

```powershell
cd D:\MQL\S3\AI\RAG-lm\backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Check that the API responds in a browser:
<http://127.0.0.1:8000/api/health>. The expected response is
`{"status":"ok"}`. Interactive documentation is available at
<http://127.0.0.1:8000/docs>.

## 2. Web Application (Terminal 2)

### Initial Installation

```powershell
cd D:\MQL\S3\AI\RAG-lm\web
npm install
Copy-Item .env.example .env
```

### Start

```powershell
npm run dev
```

Open the address displayed by Vite, usually <http://localhost:5173>. The web
application on this PC uses `http://localhost:8000/api` by default.

## 3. Expo Mobile Application (Terminal 3)

### Initial Installation

```powershell
cd D:\MQL\S3\AI\RAG-lm\mobile
npm install
Copy-Item .env.example .env
```

### Start on a Physical Phone

1. Connect the phone and PC to the same Wi-Fi network.
2. Find the PC's current IPv4 address by running `ipconfig`. Locate
   **IPv4 Address** under the active Wi-Fi adapter, for example
   `192.168.1.25`.
3. Edit `mobile\.env` and replace the value with the address found:

   ```dotenv
   EXPO_PUBLIC_API_BASE_URL=http://192.168.1.25:8000/api
   ```

4. Start Expo:

   ```powershell
   cd D:\MQL\S3\AI\RAG-lm\mobile
   npm run start -- --lan
   ```

5. Scan the QR code with Expo Go. If Expo cannot connect, verify that the phone
   is on the same Wi-Fi network, then restart Expo after changing `.env`.

## After Changing Wi-Fi

A network change may update the PC's IPv4 address. If the mobile application
shows **Network Error**:

1. Connect the PC and phone to the new Wi-Fi network.
2. Run `ipconfig` on the PC and find the new **IPv4 Address** for the active
   Wi-Fi adapter.
3. Update `EXPO_PUBLIC_API_BASE_URL` in `mobile\.env`:

   ```dotenv
   EXPO_PUBLIC_API_BASE_URL=http://NEW-IP-ADDRESS:8000/api
   ```

   Example:
   `EXPO_PUBLIC_API_BASE_URL=http://192.168.0.42:8000/api`.

4. Restart Expo (`Ctrl+C`, then `npm run start -- --lan`). Keep the backend
   running with `--host 0.0.0.0`.
5. Open `http://NEW-IP-ADDRESS:8000/api/health` from the phone's browser. If
   it does not respond, allow Python or port 8000 through the Windows firewall
   on the **Private** network. Do not disable the firewall.

For an Android emulator, the default address
`http://10.0.2.2:8000/api` usually works and should not be replaced with the
Wi-Fi IP address. For the web application on the PC, keep the default
`localhost` address.
