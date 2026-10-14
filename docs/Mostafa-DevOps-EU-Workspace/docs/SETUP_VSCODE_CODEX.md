# Set up VS Code + Codex (Windows)

Official guidance, checked 14 October 2026:
- Codex IDE extension: https://developers.openai.com/codex/ide
- OpenAI Help Center — using Codex with a ChatGPT plan: https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan
- VS Code download: https://code.visualstudio.com/

1. Extract this folder to a local Windows directory.
2. Open the folder in **Visual Studio Code** (VS Code, not the full Visual Studio IDE).
3. Open **Extensions** (`Ctrl+Shift+X`). Search **Codex**, verify publisher **OpenAI**, and install the official Codex IDE extension. Alternatively, follow the extension link from the official Codex IDE page above.
4. Click the **Codex** icon in the VS Code activity bar. If hidden: `Ctrl+Shift+P` > `Codex: Open Codex Sidebar`.
5. Sign in to Codex with your ChatGPT account and authorize the environment when prompted.
6. Keep this folder open. Start with the prompt in `CODEX_FIRST_TASK.md`. Codex can then use `AGENTS.md` as workspace context.
7. Use a Git checkpoint before accepting significant edits. Review diffs and run tests before pushing code.

Optional (if your existing code uses Linux tools heavily): set up WSL 2 and open the project in a WSL window with the VS Code Remote - WSL extension. This is not required just to open the workspace or read the docs.

## Architecture of the workflow

ChatGPT DEVOps project = strategy, research, interview / outreach planning.  
VS Code = local working directory and code editor.  
Codex IDE extension = coding agent that reads local files after sign-in.  
GitHub/GitLab = selected publishable, sanitized evidence / version control.

These are **not automatically the same storage**. Downloaded files must be placed in the VS Code workspace, and later edits must be synced intentionally (e.g., by Git or re-uploading files).

## Safety
Do not put live AWS access keys, Azure credentials, Terraform state, kubeconfigs, client secrets or private applications into this workspace or a public GitHub repository. Do not run costly cloud deployments without a plan and explicit approval.
