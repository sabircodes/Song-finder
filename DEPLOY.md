# Put Song Finder online

Right now the app only runs on your own computer. To let other people use it, it must run on a computer that is always on and connected to the internet.

**You need two things**

| What | In simple words |
|---|---|
| A small **Linux server** with Docker | A computer you rent, which never sleeps |
| A **domain name** | An easy address, such as `songs.example.com` |

**Why a domain?** Browsers only allow the microphone on safe pages, the ones that start with `https://`. A tool called Caddy makes the page safe by itself, but it needs a domain to do that.

## 1. Prepare

1. In your domain settings, add an `A` record with the server's IP address. This tells the internet which computer your address belongs to.
2. Open ports 80 and 443 in the server's firewall. These are the doors that web pages use.

## 2. Start the app on the server

```
git clone https://github.com/sabircodes/Song-finder.git
cd Song-finder
```

Create a file named `.env` next to `docker-compose.yml`. Never commit it.

```
SITE_ADDRESS=songs.example.com
DB_PASSWORD=a-long-random-password
ADMIN_KEY=another-long-random-password
```

Use only letters and numbers in `DB_PASSWORD`, because it becomes part of an address. `openssl rand -hex 24` makes a good one.

```
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```

## 3. Copy the songs

The server only needs the fingerprints, not the music.

On your computer (Git Bash, Mac or Linux):

```
docker compose exec -T db pg_dump -U song --data-only -Fc song > songs.dump
scp songs.dump YOUR_SERVER:Song-finder/
```

On the server:

```
docker compose exec -T db pg_restore -U song -d song --data-only < songs.dump
docker compose exec -T db psql -U song -c "DELETE FROM songs WHERE license = 'local testing only'"
docker compose exec -T db psql -U song -c "ANALYZE"
```

The `DELETE` removes songs you only had for testing at home.

## 4. Check it

- Open `https://YOUR_DOMAIN` and try a sample.
- Open it on your phone and use the Listen button.
- `https://YOUR_DOMAIN/api/health` should show three times `true`.

## Update it later

```
git pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
```
