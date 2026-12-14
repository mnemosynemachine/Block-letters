FROM python:3.12-slim
WORKDIR /game
COPY server.py accounts.py nwl.py ./
COPY docs/index.html docs/Block-Letters-Words.txt docs/SCOWL-LICENSE docs/WORDNET-LICENSE docs/bot-vocabulary.txt docs/BOT-VOCABULARY-LICENSE.txt docs/manifest.webmanifest docs/sw.js docs/icon.svg docs/brand-symbol.svg docs/credits.html docs/material-marble.svg docs/material-black-marble.svg docs/material-wood.svg docs/material-felt.svg ./docs/
RUN mkdir -p /data && chown 10001 /data
ENV BLOCK_LETTERS_DB=/data/game.sqlite3 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
USER 10001
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8080')+'/healthz', timeout=2)"]
CMD ["python","server.py"]
