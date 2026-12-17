#!/bin/sh
export GEMINI_API_KEY=$(cat /tmp/gemini3.key)
export GEMINI_CLI_TRUST_WORKSPACE=true
exec /home/sandbox/.npm-global/bin/gemini --acp --model gemini-3.1-flash-lite --approval-mode yolo
