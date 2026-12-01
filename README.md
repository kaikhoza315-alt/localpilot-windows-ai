# LocalPilot

LocalPilot is a Windows desktop assistant starter. It chats with a model served by Ollama on the same PC by default and can request approval to open a short list of Windows apps or an `http(s)` website.

The workbench includes a dashboard, local profile, weekly goals, categorized checklists, a staged product roadmap, pitch-readiness guide, AI assistance, cybersecurity guidance, and a read-only code reviewer. The pitch guide covers problem, customer, product differentiation, market evidence, business model, team, risks, milestones, and use of funds; it does not invent traction or investor interest. Code review reads the chosen file into the prompt; it does not run or edit the file. Assistant modes include General, Executive, Sales, Operations, Finance, HR, Support, and Security. These are prompt presets; they do not connect to company systems or provide professional financial, HR, or security services.

On launch, LocalPilot types in its wordmark above a rotating, multicolor code donut on a black canvas. The workspace uses a black-and-white interface, and the matching monochrome LocalPilot mark is bundled as the app icon.

The LocalPilot mark is in `assets/localpilot.svg` and is used in the app header, launch screen, and Windows app icon. The PNG and ICO assets can be regenerated with `python assets/make_logo.py` using only Python's standard library; the Windows build includes them in the downloadable executable.

## Product portfolio

Open [`portfolio/index.html`](portfolio/index.html) for the product portfolio page. The page distinguishes the working Windows prototype from future plans and does not claim unverified traction or integrations. The GitHub Actions workflow in `.github/workflows/pages.yml` can publish it with GitHub Pages after Pages is enabled for the repository.

## Run it

1. Install Ollama for Windows from [ollama.com/download](https://ollama.com/download) and start it.
2. In PowerShell, download the local model used for this demo:

   ```powershell
   ollama pull qwen3.5:4b
   ```

   Model licenses and hardware requirements vary. Review the model page before distributing it.
3. Install Python 3.10 or newer if it is not already installed.
4. In this folder, run:

   ```powershell
   python main.py
   ```

The app discovers models already installed in Ollama. Select one in the top-right model menu. Ollama is MIT licensed; each model has its own license and hardware requirements, so review the model page before use or redistribution. LocalPilot requests use a 4K context, disable extended thinking, cap replies at 256 tokens, and ask Ollama to keep the model loaded for ten minutes after a request. Approved Windows app and website actions are available only in Local Ollama mode, and action tools are sent only when the user asks for a supported action. The first Qwen3.5 4B reply on the current demo PC took about 103 seconds, so response speed still needs work. The profile, weekly goals, and checklist are saved locally under `%LOCALAPPDATA%\LocalPilot\workspace.json`; after sign-in, those three items sync to the LocalPilot workspace row in Supabase. Chat history remains local and is never synced.

The optional `qwen3.5:0.8b` model answered a tiny prompt in about 24 seconds on the same PC, but its answer was too weak for a funding demo. The app keeps `qwen3.5:4b` selected by default; users can choose a smaller model from the model menu.

## Voice typing

In AI Assistance, choose **Voice typing** to focus the message box and open Windows voice typing with **Windows + H**. This uses Windows dictation, not an audio model bundled with LocalPilot; follow your Windows microphone and speech privacy settings. Text is sent to the selected AI only after you press Send. In local Ollama mode it goes to Ollama on this PC. Cloud providers still require a separate confirmation before each request.

## Product and funding workspace

The roadmap separates the current desktop MVP from a Mac/phone companion and longer-term glasses/VR ideas. Those are hypotheses, not funded or built features. The research workflow asks the selected assistant to cite public sources and distinguish evidence from assumptions; web research requires an Ollama web-search key. Funding preparation focuses on customer discovery before market-size claims. The [NSF Seed Fund project-pitch guidance](https://seedfund.nsf.gov/apply/project-pitch-information/) emphasizes meaningful customer problems and commercial potential, while [Y Combinator's pitch guidance](https://www.ycombinator.com/library/4b-how-to-pitch-your-company) recommends clearly explaining the startup and its customer.

## Account sign-in

Use **Sign in** to create an account or log in through the existing Supabase project. Email and password are sent to Supabase Auth only when you choose to sign in or create an account. The session is held in app memory and is cleared when you close LocalPilot. When signed in, the profile, weekly goals, and checklist sync to a per-user row protected by row-level security. Chat history is not uploaded or synced to Supabase. Email confirmation may be required by the project's Auth settings. The app uses a Supabase publishable key; it does not use a server secret. Sign-up and sign-in still need a real user credential test before inviting pilot users.

## Optional cloud AI

Choose **ChatGPT** or **Claude** in the top bar and select **AI connections** to enter an API key. This uses the provider's API, not a ChatGPT Plus or Claude web-app login, and API usage may cost money. The key stays in memory for this session and is not saved to a file. Local Ollama remains the default. Before each cloud request, LocalPilot shows a confirmation; if approved, the current prompt and recent chat context are sent to that provider. Provider data handling follows that provider's API terms, so cloud use cannot promise that the provider never processes or retains request data. Keep sensitive information in local mode.

## Optional web research

Click **Connect web** and paste an Ollama web-search API key created at [ollama.com/settings/keys](https://ollama.com/settings/keys). The key is held in memory for the current app session. The local model can then request a public web search, but LocalPilot asks you to approve each search first. Only the search query and result limit are sent to Ollama's web API; the local chat history is not sent. Search results are treated as untrusted and the assistant is prompted to cite source URLs. This adds retrieval for current information; it does not train or update the model.

## Current PC actions

- Open Notepad, Calculator, File Explorer, Paint, or Task Manager.
- Open a public `http://` or `https://` URL in the default browser.
- Every action shows an approval prompt first. The app validates tool names and arguments against an allowlist and starts apps without invoking a shell.

Meeting note text is sent to the local Ollama service on this PC when submitted. Attach notes reads a selected `.txt`, `.md`, or `.csv` file into the composer (up to 12,000 characters); Save chat writes the visible conversation to a text file you choose. Use Ctrl+Enter to send. The app keeps only the last six user turns in model context to reduce latency and memory use.

This is an MVP scaffold, not yet a packaged installer. Run `powershell -ExecutionPolicy Bypass -File .\build_windows.ps1` to create `dist\LocalPilotDemo.exe`. It does not control arbitrary screen content, type into other apps, or inspect the whole computer. More powerful controls should be added as explicit, narrow actions with previews and approval prompts.

## Project license

The LocalPilot starter code is MIT licensed. Ollama and each downloadable model have their own licenses; check those separately.
