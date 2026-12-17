#!/bin/sh
export GEMINI_API_KEY=$(cat /tmp/gemini.key)
export GEMINI_CLI_TRUST_WORKSPACE=true
exec /home/sandbox/.npm-global/bin/gemini --acp --model gemini-3-flash-preview --approval-mode yolo
