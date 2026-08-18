Goal

This folder contains ready-to-deploy scripts and systemd unit templates to create a local copy of a Minecraft server you host on Aternos. The files are templates — review and edit paths, memory, and user names before installing on your Linux host.

Files created
- mc-backup.sh               — backup script (place in /usr/local/bin and make executable)
- minecraft-myserver.service — systemd unit to run the Minecraft server (place in /etc/systemd/system)
- minecraft-backup.service   — systemd oneshot service used by the timer
- minecraft-backup.timer     — systemd timer to run daily backups

High-level steps to make a full copy of your Aternos server to a self-hosted Linux machine

1) Download the Aternos backup (manual)
- Open the Aternos web panel and go to your server -> Backups.
- Create a fresh backup and Download it to your local PC. You will receive a ZIP or TAR archive that includes world, plugins/mods, and config files.

2) Transfer the backup to the target Linux host
- Use scp, rsync, or SFTP to copy the backup file to the Linux machine.
  Example: scp my-aternos-backup.zip user@server:/tmp/

3) Prepare the server directory on the Linux host
- Choose the server path (defaults used in templates: /srv/minecraft/myserver)
  sudo mkdir -p /srv/minecraft/myserver
  sudo useradd -r -m -U -d /srv/minecraft/myserver minecraft || true
  sudo chown -R minecraft:minecraft /srv/minecraft/myserver

4) Extract the backup contents
- As root or using sudo, extract the files into the server directory. Example for zip:
  sudo apt install -y unzip  # if needed
  sudo unzip /tmp/your-aternos-backup.zip -d /srv/minecraft/myserver
  sudo chown -R minecraft:minecraft /srv/minecraft/myserver

5) Obtain the correct server jar
- If vanilla: download the matching minecraft server jar from Mojang.
- If Paper/Spigot: get the matching paper jar from https://papermc.io/
- If Forge/Fabric (modded): download the correct installer and install the server jar matching your modloader and version. Place the resulting server jar into /srv/minecraft/myserver

6) Accept EULA
- Edit /srv/minecraft/myserver/eula.txt and set eula=true

7) Deploy systemd units and backup script (example commands)
- Copy the service files to /etc/systemd/system:
  sudo cp minecraft-myserver.service /etc/systemd/system/
  sudo cp minecraft-backup.service /etc/systemd/system/
  sudo cp minecraft-backup.timer /etc/systemd/system/
- Install the backup script and make it executable:
  sudo cp mc-backup.sh /usr/local/bin/mc-backup.sh
  sudo chmod +x /usr/local/bin/mc-backup.sh
- Reload and enable services:
  sudo systemctl daemon-reload
  sudo systemctl enable --now minecraft-myserver
  sudo systemctl enable --now minecraft-backup.timer

8) Start and test
- Check server logs:
  sudo journalctl -u minecraft-myserver -f
- Connect with a Minecraft client with the exact same version/mods.

9) Restore to another Aternos server (duplicate on Aternos)
- On the target Aternos account/server: use the Backups -> Upload feature to upload the zip you downloaded earlier and then restore it from the Aternos UI.
- Ensure the target Aternos server is set to the same server software/version as the backup.

Notes, pitfalls and tips
- Aternos does not provide a public API for full automation; downloading from the web panel is the supported/manual way.
- For modded servers, the server jar (Forge/Fabric) and every mod version must match the world and client exactly.
- If your world is large, use rsync or scp to copy rather than web upload where possible. Aternos upload limits may apply.
- Consider configuring rclone in mc-backup.sh to copy backups to Google Drive/S3/remote server for off-site retention.

If you want, next actions I can take for you
- Commit these files to the repo and create a draft PR (I can do that here).
- Generate a variant of the service and script that uses a different Xms/Xmx or runs the server under a different path.
- Create a Windows (NSSM) service template too.

Mod fetcher (Modrinth + CurseForge)
- mod_fetch.py — Python script to download a Modrinth mod and its declared dependencies. Place it in your repo and run it to populate the server's mods/ directory.
- mc-modfetch.sh — small wrapper to run mod_fetch.py

Examples
- Download a Modrinth slug into the server mods folder:
  ./mc-modfetch.sh modmenu --dest /srv/minecraft/myserver/mods --mc-version 1.19.4 --loader fabric

- Download ALL available versions of a Modrinth project (each version will be placed into a subfolder named after the version):
  ./mc-modfetch.sh modmenu --dest /srv/minecraft/myserver/mods --all-versions

- If you want dependencies resolved for every version (this can download a lot):
  ./mc-modfetch.sh modmenu --dest /srv/minecraft/myserver/mods --all-versions --include-deps-for-all

- Download from CurseForge (requires CURSEFORGE_API_KEY env var and a numeric mod id):
  export CURSEFORGE_API_KEY="YOUR_KEY"
  ./mc-modfetch.sh 3006 --dest /srv/minecraft/myserver/mods --mc-version 1.19.4

Notes
- Modrinth support works without an API key and will attempt to download the selected version and its dependencies.
- The --all-versions option will download every Modrinth version's files into separate subfolders (useful for archiving or testing on multiple Minecraft versions). By default the script will NOT resolve dependencies for every version to avoid very large downloads; use --include-deps-for-all to enable that behavior.
- CurseForge requires an API key; if you don't have one the script will tell you how to supply it.

I'm an AI assistant using Copilot CLI runtime in VS Code — tell me which next step to perform (deploy files to a Linux host, commit changes, or produce a different memory/path configuration).