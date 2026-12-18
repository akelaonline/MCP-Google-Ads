[Español](README.md) · [**English**](README.en.md)

![Google Ads MCP · Alejandro José, Akela](docs/assets/akela-mcp.svg)

# Google Ads MCP

**Ask Claude or ChatGPT what changed in your campaigns.** Check spend, find search terms that drove conversions and decide where to intervene. If you enable editing in Google Ads, you can review proposed changes before confirming them.

> Compare the last 7 complete days with the previous 7. Show me the three campaigns with the biggest increase in cost per conversion. Include spend, conversions and currency. Make no changes.

## v0.20.0 preview · Approve each change locally

**[Download preview (.zip)](https://github.com/akelaonline/MCP-Google-Ads/archive/fefda0394e885678bcf60176c314538a9fbff93f.zip)** · [Editing guide](https://github.com/akelaonline/MCP-Google-Ads/blob/fefda0394e885678bcf60176c314538a9fbff93f/docs/EDITORS.md#english) · [Development status](https://github.com/akelaonline/MCP-Google-Ads/pull/24)

Ask Claude Desktop for a proposal and review the change in a separate dialog on your computer. Rejecting, dismissing or waiting 70 seconds blocks the operation. Whoever controls that desktop can approve. Use a private session without agent screen control.

| Service | What you can test |
| --- | --- |
| Google Ads | Create paused campaigns and change dates, status or budgets. |
| Tag Manager | Edit supported events, measurement constants and links in drafts. Publishing an existing version requires separate permission and approval. |
| Analytics 4 | Rename properties and streams, create key events or change counting methods. |

**Already installed?** Open this version’s installer and select **Crear perfil con aprobación local**. Package updates keep the old launcher. Reuse your desktop OAuth client, select editing options under **Acceso** and authorize in Google. Enable only the new editors in Claude for testing.

### Install with Claude Code

Copy the following into a local Claude Code session. For manual setup, open `Instalar.command` on Mac or `Instalar.cmd` on Windows.

```text
Set up Google MCP Community v0.20.0 in a fresh directory.
Repository https://github.com/akelaonline/MCP-Google-Ads
Fetch branch feature/supervised-editors-020 and verify commit
fefda0394e885678bcf60176c314538a9fbff93f
Use that exact commit. Preserve my current installations and permissions.
Check prerequisites and open the local wizard. Guide me through creating
an independent Claude Desktop profile with local approval.
I will enter credentials, authorize Google and select permissions.
Do not read or copy secrets, interact with approval dialogs,
change Google data or publish anything.
```

Quit the Code session, restart Claude Desktop and request a read-only query. Claude starts the local connector without the installer terminal. Test rejection on a disposable resource before using live data.

## Stable release · v0.18.1

**[Download the v0.18.1 installer (.zip)](https://github.com/akelaonline/MCP-Google-Ads/archive/refs/tags/v0.18.1.zip)** · [Step-by-step guide](docs/START.md) · [Manual Ads setup](MANUAL.en.md)

The ZIP includes Google Ads, Tag Manager and Analytics 4. [Release notes](https://github.com/akelaonline/MCP-Google-Ads/releases/tag/v0.18.1). Use the link above for the wizard. **Code → Download ZIP** on the default branch gives you the manual setup.

## First connection

1. **Extract the ZIP.** You need [Python 3.11 or later](https://www.python.org/downloads/), internet access and about 2 GB of free space.
2. **Start the installer.** On Mac, open `Instalar.command`. On Windows, open `Instalar.cmd`. On Linux, run `python3 -I scripts/community_wizard.py` from the extracted folder. Keep the terminal open.
3. **Choose services.** Google Ads alone is enough for campaign analysis. The wizard is in Spanish. Select **Es mi primera vez** for first-time setup or **Ya tengo un cliente OAuth** if you already have a client.
4. **Connect Google.** Use the **Desktop app** OAuth client for your project or organization. Authorize in Google, pick your account and click **Verificar conexión** to check the connection. Start in read-only mode.
5. **[Connect Claude Desktop or ChatGPT](docs/START.md#connect-your-ai-client)** and ask for the account name, currency and time zone. Check the result before analyzing campaign data.

[Update or resume](docs/START.md#existing-installations) · [Team setup](docs/START.md#team-setup) · [Troubleshooting](docs/START.md#troubleshooting)

## What you can do

| Service | Example | Wizard access |
| --- | --- | --- |
| Google Ads | Compare campaigns, find spend without conversions and propose budget changes | Read-only by default. Optional editing with confirmation |
| Tag Manager | Check which trigger fires a tag and where it sends data | Read-only |
| Analytics 4 | Identify the web stream and check recent events | Read-only |

The MCP server runs on your computer. Your AI client requests data from the server, which calls Google APIs with your permissions. Authorizations stay on your computer. Your AI provider may receive query results. **Keep keys, tokens and credential files out of chats and issues.**

## Before editing

Start with a test account. Ask for the account, campaign, current value and proposed value. Check whether the budget is shared. Confirm only the specific action you want to apply. [Permissions and auditing](docs/SAFETY.md).

## Author and community

I’m **[Alejandro José · Akela](https://github.com/akelaonline)**. I built this for a question that comes up often in agency work. When cost per conversion changes, which campaign explains it? I want to check the numbers before touching a budget.

[Examples](docs/EXAMPLES.md) · [Tools](docs/TOOLS.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Report an issue](https://github.com/akelaonline/MCP-Google-Ads/issues/new) · [MIT license](LICENSE)

[MKT Marketing Digital](https://mktmarketingdigital.com) · [Marketing Digital Experience](https://marketingdigitalexperience.com) · [Instagram](https://www.instagram.com/akelaonline/) · [X](https://x.com/akelaonline) · [Contact](mailto:alejandro@mktmarketingdigital.com)
