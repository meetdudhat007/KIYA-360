# Publishing KNIT 360 on a server

KNIT 360 runs on one Linux server with Docker: Caddy (HTTPS) in front of the Next.js app and the Django API, with MySQL and the scheduler beside them. The files are in `infrastructure/production/`. The site starts **empty**: no sample records.

Two ways to get a server:

| | A. Oracle Cloud Always Free | B. A small paid VPS |
| --- | --- | --- |
| Cost | Free, within Oracle's Always Free limits | Monthly fee |
| Card | Asked at sign-up for an identity check | Yes |
| Online | Always, no tunnel, your PC can be off | Always |
| Address | `https://140-238-1-2.sslip.io` (your IP with dashes), or your own domain | The same |

The steps after "Create the server" are the same for both.

## A. Oracle Cloud Always Free

Oracle's limits as its documentation stated them on 4 November 2026. Check the Console's *Limits, Quotas and Usage* page before creating anything, because Oracle has changed them before.

- **Time:** Always Free lasts for the life of the account. The 30-day trial credit is separate: when it ends, Always Free servers keep running and the card is not charged unless you upgrade the account.
- **Server:** Ampere A1, 2 OCPUs and 12 GB memory in total, in your home region only.
- **Disk and traffic:** 200 GB of disk, boot disk included, and 10 TB outbound a month.
- **Idle servers:** Oracle may reclaim a server whose CPU, network and memory use all stay under 20% for 7 days. Keep backups off the server.

1. **Sign up** at oracle.com/cloud/free. Pick your home region with care. Create only resources marked *Always Free*. If creating the server says "out of host capacity", try another availability domain or try again later.
2. **Create the server**: Compute → Instances → Create instance.
   - Image: **Canonical Ubuntu 24.04**.
   - Shape: **Ampere VM.Standard.A1.Flex**, **2 OCPUs, 12 GB memory**. Do not go higher.
   - Download the SSH key it offers. Write down the **public IP address**.
3. **Open ports 80 and 443** in the subnet: Security List → Add Ingress Rules, source `0.0.0.0/0`, TCP, port `80`; a second rule for `443`. Then, on the server (step 4), Oracle's Ubuntu also blocks them:

   ```bash
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80 -j ACCEPT
   ```

   ```bash
   sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
   ```

   ```bash
   sudo netfilter-persistent save
   ```

## B. A small paid VPS

Any provider with Ubuntu 24.04 and at least 2 GB of memory works. Open ports 22, 80 and 443 in its firewall.

## On the server (both)

4. **Connect** from your PC in PowerShell, with your key and IP:

   ```powershell
   ssh -i path\to\key.key ubuntu@140.238.1.2
   ```

5. **Install Docker:**

   ```bash
   curl -fsSL https://get.docker.com | sudo sh
   ```

6. **Get the code.** For a private repository, GitHub asks for your username and a personal access token as the password.

   ```bash
   git clone -b rebuild-django-nextjs https://github.com/meetdudhat007/KIYA-360.git
   ```

   ```bash
   cd KIYA-360/infrastructure/production
   ```

7. **Fill in the settings:**

   ```bash
   cp .env.example .env
   ```

   ```bash
   nano .env
   ```

   - **SITE_HOST**: your IP with dashes in place of dots, then `.sslip.io`, e.g. `140-238-1-2.sslip.io`. With your own domain, point it at the IP and put the domain here.
   - **DJANGO_SECRET_KEY** and **DB_PASSWORD**: two long, different random strings. Make each with `openssl rand -base64 36`. Keep a copy of the database password somewhere safe.

   Save with `Ctrl + O`, `Enter`, `Ctrl + X`.

8. **Start it.** The first run builds the images, which takes a while:

   ```bash
   sudo docker compose up -d --build
   ```

9. **Make your login.** It asks for the password twice; nothing is shown as you type:

   ```bash
   sudo docker compose exec backend python manage.py create_admin you@example.com
   ```

10. **Open** `https://<SITE_HOST>` and sign in. The first visit can take a minute while the certificate is issued.

Then set up the company under **Setup → Company** (its chart of accounts is made for you), and add employees, users, items and customers.

## Looking after it

All commands run in `KIYA-360/infrastructure/production` on the server.

**Update to new code.** The backend brings the database up to date when it starts.

```bash
git pull
```

```bash
sudo docker compose up -d --build
```

**Back up the database**, then copy the file off the server (for example with `scp` from your PC):

```bash
sudo docker compose exec mysql sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" --single-transaction knit360' > knit360-backup.sql
```

**Restore a backup** into an empty database, then rebuild the search index:

```bash
sudo docker compose exec -T mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" knit360' < knit360-backup.sql
```

```bash
sudo docker compose exec backend python manage.py rebuild_search
```

**See what is running, or why something failed:**

```bash
sudo docker compose ps
```

```bash
sudo docker compose logs --tail 100 backend
```

**Stop it** without losing data. Never add `-v`: that deletes the database and uploaded files.

```bash
sudo docker compose down
```
