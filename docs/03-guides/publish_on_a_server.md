# Publishing KNIT 360 for free

There are two ways to publish KNIT 360 without paying and without a domain of your own. Both start the site **empty**: installing the app adds its menus and dashboards but no sample records (`DEC-060`).

| | A. Oracle Cloud Always Free | B. This PC + free tunnel |
| --- | --- | --- |
| Cost | Free, within Oracle's Always Free limits | Free, no account needed |
| Card | Asked at sign-up for an identity check | Not needed |
| Online | Always | Only while this PC and Docker are on |
| Address | Fixed, e.g. `https://140-238-1-2.sslip.io` | `https://….trycloudflare.com`, which changes each time the tunnel restarts |

The files used are in `infrastructure/production/`. `Containerfile` builds Frappe 15.121.1 with knit360_core. `compose.yml` runs every part of the system, including the scheduler that sends task reminders. `.env.example` lists the settings you fill in.

## A. Oracle Cloud Always Free

Oracle's limits, as its documentation stated them on 4 November 2026. Check the Console's *Limits, Quotas and Usage* page before creating anything, because Oracle has changed them before.

- **Time:** Always Free lasts for the life of the account. The 30-day, $300 trial is separate: when it ends the account stays active, Always Free servers keep running, and the card is not charged unless you upgrade.
- **Server:** 2 OCPUs and 12 GB memory in total (1,500 OCPU hours and 9,000 GB hours a month), in your home region only. Going over the Ampere limit gets every Ampere server disabled, then deleted after 30 days.
- **Disk and traffic:** 200 GB of disk, boot disk included, and 10 TB of outbound data a month.
- **Idle servers:** Oracle may reclaim a server if, over 7 days, its CPU (95th percentile), network and memory use are all under 20%. The documentation does not say whether that stops or deletes the server, so keep backups off it.

1. **Sign up** at oracle.com/cloud/free. Pick your home region with care: free servers can only be created there. Check that the resources you pick are marked *Always Free*; anything else is charged. Oracle sometimes refuses a sign-up. If creating the server gives "out of host capacity", try another availability domain, try again later, or use option B.
2. **Create the server.** Go to Compute → Instances → Create instance:
   - Image: **Canonical Ubuntu 24.04**.
   - Shape: **Ampere VM.Standard.A1.Flex**, with **2 OCPUs and 12 GB memory**, the whole Always Free allowance. Do not go higher.
   - Download the SSH key it offers. Write down the instance's **public IP address**.
3. **Open ports 80 and 443** in two places:
   - In the instance's subnet, open **Security List → Add Ingress Rules**. Source `0.0.0.0/0`, TCP, destination port `80`; add a second rule for `443`.
   - On the server itself (step 4 explains connecting); Oracle's Ubuntu blocks these ports by default:
     ```bash
     sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
     ```
     ```bash
     sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
     ```
     ```bash
     sudo netfilter-persistent save
     ```
4. **Connect** from your PC (PowerShell), using the key you downloaded and your IP:
   ```bash
   ssh -i path\to\key.key ubuntu@140.238.1.2
   ```
5. **Install Docker:**
   ```bash
   curl -fsSL https://get.docker.com | sudo sh
   ```
6. **Get the code.** If the repository is private, GitHub asks for your username and a personal access token in place of the password.
   ```bash
   git clone https://github.com/meetdudhat007/KIYA-360.git
   ```
   ```bash
   cd KIYA-360
   ```
7. **Fill in the settings:**
   ```bash
   cp infrastructure/production/.env.example infrastructure/production/.env
   ```
   ```bash
   nano infrastructure/production/.env
   ```
   - **SITE_NAME**: the IP address with dashes in place of dots, followed by `.sslip.io`, e.g. `140-238-1-2.sslip.io`.
   - **ADMIN_PASSWORD** and **DB_ROOT_PASSWORD**: two long, different passwords. Make each with `openssl rand -base64 24`.

   Save with `Ctrl + O`, `Enter`, then `Ctrl + X`. Keep the admin password safe: it is how you sign in.
8. **Start it.** The first run builds the image, which can take a long time on 2 OCPUs, then creates the site:
   ```bash
   sudo docker compose -f infrastructure/production/compose.yml --profile server up -d --build
   ```
   Follow the site creation. It is done when the log stops after enabling the scheduler; `Ctrl + C` only stops the watching.
   ```bash
   sudo docker compose -f infrastructure/production/compose.yml logs -f create-site
   ```
9. **Open** `https://<SITE_NAME>` and sign in as **Administrator**. The first visit can take a minute while the certificate is issued.

## B. This PC with a free tunnel

On this PC, in PowerShell, in the `KIYA-360` folder, with Docker Desktop running:

1. Copy the settings file:
   ```bash
   copy infrastructure\production\.env.example infrastructure\production\.env
   ```
   Open it in Notepad. Set **SITE_NAME** to `knit360.site` and put your own two passwords in **ADMIN_PASSWORD** and **DB_ROOT_PASSWORD**.
2. Start it. The first run builds for 10–20 minutes.
   ```bash
   docker compose -f infrastructure/production/compose.yml --profile tunnel up -d --build
   ```
3. Find your public address. It is the `https://….trycloudflare.com` line in the tunnel's log:
   ```bash
   docker compose -f infrastructure/production/compose.yml logs tunnel
   ```
   Share that link and sign in as **Administrator**. If the PC restarts, run step 3 again: the link will have changed.

## After publishing

Sign in as Administrator. Then set up the company, employees and users, as described in `furnace_erp_test_and_user_guide.md`.

**Updating to new code.** Do this in the `KIYA-360` folder; on the server, put `sudo` before `docker`. Use `--profile tunnel` in place of `--profile server` for option B.

```bash
git pull
```
```bash
docker compose -f infrastructure/production/compose.yml --profile server up -d --build
```
```bash
docker compose -f infrastructure/production/compose.yml exec backend bench --site <SITE_NAME> migrate
```

**Backups.** Copy the backup files off the machine regularly. They are inside the `sites` volume, under `<SITE_NAME>/private/backups`.

```bash
docker compose -f infrastructure/production/compose.yml exec backend bench --site <SITE_NAME> backup --with-files
```

## Current local demo status — 4 November 2026

A fresh, empty KNIT 360 site is running on this PC with Compose project name `kiya360`. The current Cloudflare Quick Tunnel URL is printed by:

```powershell
docker logs kiya360-tunnel-1
```

The URL changes when the tunnel is recreated. The site's initial Administrator password is in the ignored local file `infrastructure/production/.env` (`ADMIN_PASSWORD`); do not commit or share that file. The production stack, including the scheduler and both workers, is running. To stop it while keeping site data, run:

```powershell
docker compose -p kiya360 --env-file infrastructure/production/.env -f infrastructure/production/compose.yml --profile tunnel down
```

That command reopens the public tunnel; do not run it while the owner does not want a tunnel. Do not add `-v` to `down`, because that removes the database and uploaded files.

## Status update — 4 November 2026

At the owner's request, the Cloudflare Quick Tunnel was stopped after the initial demo publication. The former `trycloudflare.com` URL is offline. The remaining app containers and data volumes were left in place; the Compose stack does not publish a host port, so there is no public or direct browser URL at present.

Cleanup at the owner's request: all `kiya360` containers and the `kiya360_knit360` network were removed with Compose `down` (without `-v`). The named `kiya360_*` data volumes remain. Existing `knit-*` containers were not modified. No public URL is active.
