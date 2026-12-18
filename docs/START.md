[← Google Ads MCP](../README.en.md) · [Español](INICIO.md)

**v0.20.0 preview** · Create a new profile to [enable local approval](EDITORS.md#english). Package updates keep the old launcher.

# From download to your first query

Choose **Google Ads** for campaigns. Choose **Tag Manager and Analytics 4** to investigate click tracking. You can install all three together. The wizard is in Spanish. The labels below match the interface.

## 1. Start the wizard

[Download the preview ZIP](https://github.com/akelaonline/MCP-Google-Ads/archive/refs/heads/feature/supervised-editors-020.zip) and extract the entire folder. You need [Python 3.11 or later](https://www.python.org/downloads/) with venv and pip, internet access and about 2 GB of free disk space. Keep the folder intact.

| System | Start here |
| --- | --- |
| Mac | Double-click `Instalar.command` |
| Windows | Double-click `Instalar.cmd` with the Python launcher installed |
| Linux | Run `python3 -I scripts/community_wizard.py` from the extracted folder |

Keep the terminal and the local page at `127.0.0.1` open. Select services and click **Instalar selección**. For all three, click **Instalar Ads, Tag Manager y Analytics**. The page shows progress and elapsed time.

## 2. Choose your setup

### Team setup

If your company already configured Google, ask your administrator for the desktop OAuth client through a private channel and access to the accounts you need. Click **Ya tengo un cliente OAuth** and skip to step 3. Sign in with your own company account. Each employee authorizes a local profile.

Administrators can set an [internal audience](https://console.cloud.google.com/auth/audience) for members of the same organization. Check Workspace policies and assign separate permissions in [Ads](https://support.google.com/google-ads/answer/7459700), [Tag Manager](https://support.google.com/tagmanager/answer/6107011) and [Analytics](https://support.google.com/analytics/answer/9305788). Limit access to the client accounts each employee needs. Keep personal profiles, tokens and tunnels private.

### Existing installations

- **Interrupted installation.** If you see **Continuar con Google**, click it to resume authorization with the installed packages.
- **Update.** On the same computer, select the detected module, close clients and tunnels using it, check the box and click **Actualizar mi instalación**. Restart and test a read. To roll back, close clients again and choose **Volver a la versión anterior**. The backup covers the Python environment. Keep your configuration and audit history.
- **Add services.** Choose **Agregar servicios** for a separate profile. On a new computer, reuse the desktop client and authorize locally.
- **Missing installation.** Keep the old folder. For editable installs, follow the [manual guide](../MANUAL.en.md).

### First-time setup

Choose **Es mi primera vez**. Return to the wizard after each Google step.

1. [Select or create a project](https://console.cloud.google.com/projectselector2/home/dashboard). Check the selected project at the top of every screen.
2. Enable only the APIs you need. **Manage** means the API is already enabled.

   | Service | Required APIs |
   | --- | --- |
   | Ads | [Google Ads](https://console.cloud.google.com/apis/library/googleads.googleapis.com). Check [project access](https://developers.google.com/google-ads/api/docs/api-policy/access-levels) for real accounts. Test access covers test accounts only. |
   | Tag Manager | [Tag Manager](https://console.cloud.google.com/apis/library/tagmanager.googleapis.com) |
   | Analytics 4 | [Analytics Admin](https://console.cloud.google.com/apis/library/analyticsadmin.googleapis.com) and [Analytics Data](https://console.cloud.google.com/apis/library/analyticsdata.googleapis.com) |

3. Set up your app in [Google Auth Platform](https://console.cloud.google.com/auth/overview). Choose an [audience](https://support.google.com/cloud/answer/15549945). For an external app in testing, add your email under **Audience → Test users**.
4. Open [Clients](https://console.cloud.google.com/auth/clients), select **Create client → Desktop app**, give it a name and create it. Save the JSON privately outside the repository.

## 3. Authorize and verify

Drop the desktop JSON into the wizard. Alternatively, choose **Ingresar ID y secreto sin archivo** to enter the client ID and secret. You only need one method. If you see **Elegiste una clave de cuenta de servicio**, click **Elegir otro JSON**. Desktop files often start with `client_secret_`. Confirm the type in Google Cloud.

Click **Conectar** for each service and sign in on Google’s own page. For Ads, choose the correct account ID. Check **Es una cuenta administradora (MCC)** only to include the manager’s enabled clients. Leave editing off and click **Verificar conexión**.

**Perfil listo** means the server started. Now check that your chat can access the intended data.

## Connect your AI client

### Claude Desktop

1. Open Claude once and quit completely. On Mac, press ⌘Q.
2. In the wizard, expand **Claude Desktop → Agregar a Claude y guardar respaldo** on Mac or Windows.
3. Restart Claude and open a new chat. Enable only the connection you want to test. If the name already exists, review the [client configuration](CLIENTS.md) before making changes.

### ChatGPT

1. Expand **ChatGPT** in the wizard. Copy the server command. If there are two, Ads comes first and measurement second.
2. Follow [OpenAI’s tunnel guide](https://developers.openai.com/api/docs/guides/secure-mcp-tunnels). You need permission to create tunnels and to add MCP servers in the target workspace. Set up the official client with one private tunnel per server, its project API key and the command above as `MCP_COMMAND`.
3. With the tunnel running, open **Plugins → + → Add custom MCP server → Tunnel** in ChatGPT. Select the matching ID. The local server already uses your Google authorization. For this profile without additional MCP OAuth, select **No authentication** only on a private tunnel restricted to the intended users. Review the warning and create the plugin.
4. Keep your computer and tunnel client running. Anyone with access to the plugin could use the connected Google profile’s permissions.

## First test

- **Ads** · “Show the selected account’s name, currency and time zone. Read only.”
- **Tag Manager** · “List my accounts and ask which container to inspect. Publish nothing.”
- **Analytics 4** · “Ask which property to check and show its real-time events.”

Compare the result with Google’s console. Listing tags alone cannot confirm that an event fires on a website. Review [confirmations and auditing](SAFETY.md) before editing Ads.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| Apple cannot verify the file | The script is not notarized. Choose **Done** and verify its origin. Only if you trust the download, follow [Apple’s instructions](https://support.apple.com/en-us/102445) in **Privacy & Security**. Stop if macOS reports damage or malware. |
| Download failed | Check your network and disk space. Click **Reintentar** in the same tab. If you closed the terminal, reopen the launcher and use the new tab. |
| Access denied | Check the project, API, email and permissions. To change the account during authorization, use **Reiniciar el permiso pendiente**. |
| Missing tools | Check the active profile. Restart Claude or check your ChatGPT tunnel, then open a new chat. |

Your private `~/google-mcp-…` folder holds plain-text credentials protected by local permissions. To disconnect, stop the tunnel, remove the matching client entries and identify the profile by its `launch.py` path. Preserve audit history before deleting that profile. Check [Google connections](https://myaccount.google.com/connections) before revoking permissions that other installations may use.
