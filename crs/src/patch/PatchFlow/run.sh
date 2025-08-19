#!/bin/bash

set -e

export OPENAI_BASE_URL=$AIXCC_LITELLM_HOSTNAME
export OPENAI_API_KEY=$LITELLM_KEY
python3 -u start.py
exit 1