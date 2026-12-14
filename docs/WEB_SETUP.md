# Download, set up, and launch the website

Start with the guided launcher if this is your first time. It can install what the app needs, including Python, after you approve the downloads. You'll open the finished app in your usual browser.

The project uses 64-bit builds for Intel and Apple Silicon Macs, recent Linux distributions on x86-64 or ARM64, and Windows on x86-64. Windows on ARM has no native build of the recognition engine. [Supported engine platforms](https://opennmt.net/CTranslate2/installation.html)

## Step 1 · Download the project

1. Open the [project on GitHub](https://github.com/DidahDx/Video-transcriber-generator). If you were given a specific branch, select it.
2. Click **Code → Download ZIP**.
3. Unzip the file. On Windows, right-click it and choose **Extract All**. Open the extracted folder containing `README.md`, `launch-web.command`, and `launch-web.cmd`.

If you already have that folder, start at step 2.

## Step 2 · Set up the app

Choose guided setup or manual setup. You only need to do this once per installation.

### Guided setup

Open a terminal in the project folder.

- **macOS:** Open **Terminal** using Spotlight. Type `cd` followed by a space, drag the extracted folder from Finder into Terminal, and press **Return**.
- **Linux:** Right-click the folder background and choose **Open in Terminal** if available. Otherwise, open your terminal, type `cd` followed by a space, drag the folder into the window, and press **Enter**.
- **Windows:** Open the extracted folder in File Explorer, click the address bar, type `powershell`, and press **Enter**.

Run the setup command for your computer.

| Computer | Setup command |
| --- | --- |
| macOS or Linux | `sh ./launch-web.command --setup-only` |
| Windows PowerShell | `.\launch-web.cmd --setup-only` |

Approve each download by typing **Y** when asked. The launcher may ask for three things.

1. **uv** is the setup tool. The script uses Astral's official installer on macOS/Linux and WinGet on Windows.
2. **Python 3.12** is what runs the app. uv installs it if needed.
3. **App packages** are the files the app needs to start. The launcher tries the local cache first. If setup still needs files, it asks before trying online.

Declining or closing a prompt stops setup. When you see **Setup complete**, go to step 3. If Windows reports that WinGet is unavailable, use manual setup below.

### Manual setup

**Install uv once for your computer.** Each install command below downloads software when you run it.

- **macOS:** Open **Terminal** with Spotlight. If you already have Homebrew, run `brew install uv`. Otherwise use Astral's installer command below.
- **Linux:** Open your **Terminal** app and use Astral's installer command below. If `curl` is unavailable, use the Wget command from Astral's guide or install curl through your distribution's software manager.
- **Windows:** Open **PowerShell** from the Start menu and run `winget install --id astral-sh.uv --exact --source winget`. If you don't have WinGet, follow Astral's **Standalone installer → Windows** instructions. Reopen PowerShell after installation. [Official uv installation methods](https://docs.astral.sh/uv/getting-started/installation/)

On macOS or Linux, Astral's installer command is:

```sh
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Close and reopen your terminal. Run `uv --version` to check that the install worked.

Open a terminal in the extracted project folder using the instructions under [Guided setup](#guided-setup).

Run these two setup commands, one at a time. They install Python 3.12 and the app's locked packages.

```text
uv python install 3.12
uv sync --locked --no-dev --inexact --python 3.12
```

## Step 3 · Launch the website

If you used guided setup, open the launcher again without `--setup-only`.

| Computer | How to launch |
| --- | --- |
| macOS | Double-click **launch-web.command** in Finder, or run `sh ./launch-web.command` from Terminal. |
| Linux | Run `sh ./launch-web.command` from the project folder. |
| Windows | Double-click **launch-web.cmd** in File Explorer, or run `.\launch-web.cmd` from PowerShell. |

You can also use the launcher to do setup and launch together on your first run. It still asks before any setup downloads.

If you used manual setup, run the following command from the project folder. It uses the files already installed on your computer.

```text
uv run --offline --no-sync --no-python-downloads --python 3.12 -- python -m transcriber.web
```

### Open the site and try a short file

1. When you see **Open … in your browser**, enter that address in your browser. It's usually [http://127.0.0.1:8765](http://127.0.0.1:8765). Keep the launcher window open.
2. Choose **File**, pick a short audio or video file, and click **Transcribe**. A first job using an uncached speech model downloads its free model weights. This is separate from setup and can be a large download. You can download the model ahead of time in **Manage models** below **Transcribe**. Pick a model under **Model to download**, click **Check and download model**, then click **Use** once it appears under **Downloaded models**.
3. Once the transcript is ready, play it in the preview or choose an export. The app saves exports in the `transcripts` folder. To stop the website, return to the launcher window and press **Ctrl+C**.

[Using the website](WEB_GUIDE.md)

## Common setup problems

- **The browser can't open the address.** Check that the launcher window is still running and copy the full address it printed. If it reports the port is busy, add `--port 8766` to the end of the manual launch command.
- **A Windows error mentions a missing DLL.** Install the x64 Microsoft Visual C++ Redistributable, then reopen the launcher. [Microsoft's Visual C++ downloads](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist)
- **A YouTube link asks for a JavaScript runtime.** Install the current LTS version of Node.js or install Deno, then restart the website. You can try a local file while setting that up. [Node.js downloads](https://nodejs.org/en/download) · [Deno installation](https://docs.deno.com/runtime/getting_started/installation/)
- **The model is slow or runs out of memory.** Under **Settings → Language and model**, try `small` for a lighter first run and check available space under **Manage models**.

### Launch with model downloads disabled

After you've downloaded the model you want, set the following in the same terminal before running the manual launch command. You can then transcribe local files with the cached model. Online media links still need internet access.

| Terminal | Command |
| --- | --- |
| macOS or Linux | `export HF_HUB_OFFLINE=1` |
| Windows PowerShell | `$env:HF_HUB_OFFLINE = "1"` |

Closing that terminal resets the setting for your next session.
