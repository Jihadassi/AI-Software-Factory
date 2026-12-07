
#!/bin/bash
set -e

REPO="$HOME/AI-agent/AI-Software-Factory"
CONFIG="$HOME/.config/ai-factory"
RUNNER="$REPO/runner/runner.py"
URL="http://127.0.0.1:8765"

export PATH="$HOME/.npm-global/bin:$PATH"

case "$(basename "$0")" in

  factory-start)
    docker info >/dev/null 2>&1 || {
      echo "Start Docker Desktop først."
      exit 1
    }

    if ! systemctl is-active --quiet ollama; then
      sudo systemctl start ollama
    fi

    if ! pgrep -f "^python3 $RUNNER$" >/dev/null; then
      set -a
      source "$CONFIG/runner.env"
      set +a

      cd "$REPO"
      nohup python3 "$RUNNER" \
        > "$CONFIG/runner.log" 2>&1 < /dev/null &
    fi

    for i in {1..10}; do
      if curl -fsS "$URL/health" >/dev/null 2>&1; then
        docker start n8n >/dev/null
        echo "Factory startet."
        exit 0
      fi
      sleep 1
    done

    echo "Runner kunne ikke starte."
    exit 1
    ;;

  factory-stop)
    echo "Kontrollér, at ingen factory-workflows kører."
    read -r -p "Er fabrikken færdig med alle opgaver? (ja/nej): " answer

    if [ "$answer" != "ja" ]; then
      echo "Stop annulleret."
      exit 1
    fi

    set -a
    source "$CONFIG/runner.env"
    set +a

    if curl -fsS "$URL/health" >/dev/null 2>&1; then
      health=$(curl -fsS "$URL/health")
      results=$(curl -fsS \
        -H "Authorization: Bearer $RUNNER_TOKEN" \
        "$URL/results")

      if ! python3 -c '
import json, sys
health = json.loads(sys.argv[1])
results = json.loads(sys.argv[2])
sys.exit(0 if health["busy"] is False and results["results"] == [] else 1)
' "$health" "$results"; then
        echo "Runner arbejder eller har uafhentede resultater."
        exit 1
      fi
    fi

    docker stop n8n >/dev/null
    pkill -f "^python3 $RUNNER$" || true
    sudo systemctl stop ollama

    echo "Factory stoppet."
    ;;

  factory-status)
    echo "=== Docker ==="
    docker ps -a --filter name=n8n \
      --format "{{.Names}}: {{.Status}}"

    echo "=== Ollama ==="
    systemctl is-active ollama || true

    echo "=== Runner ==="
    curl -fsS "$URL/health" 2>/dev/null \
      || echo "Stoppet"
    echo
    ;;

  factory-web)
    cd "$REPO"
    bilwebapp/.venv/bin/python -m flask --app bilwebapp.app run
    ;;

esac
