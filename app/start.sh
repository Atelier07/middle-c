#!/bin/zsh
# Start the server if needed, then open the app window. The server quits one minute after the window closes.
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
U=http://127.0.0.1:${PIANO_APP_PORT:-8777}/
if ! curl -s -o /dev/null $U; then
  nohup uv run "${0:A:h}/server.py" >/tmp/middle-c.log 2>&1 &!
  for i in {1..100}; do curl -s -o /dev/null $U && break; sleep 0.3; done
fi
curl -s -o /dev/null $U || { echo "The server did not start, see /tmp/middle-c.log"; exit 1 }
open -na "Google Chrome" --args --app=$U --window-size=1280,860
