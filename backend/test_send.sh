curl -X POST \
http://127.0.0.1:8765/api/v1/providers/chatgpt_web/send \
-H "Content-Type: application/json" \
-d '{"prompt":"hello from flutter webview"}'
