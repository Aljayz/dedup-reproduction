#!/bin/bash

# ==============================================================================
# DedupCloud: Centralized Script Utilities
# ==============================================================================

# Load .env if it exists
if [ -f .env ]; then
    # Export all variables from .env
    export $(grep -v '^#' .env | sed 's/[[:space:]]*#.*//' | xargs -d '\n')
fi

# Function to get all Worker IPs
get_worker_ips() {
    grep -E '^WORKER_[0-9]+_IP' .env | sed 's/[[:space:]]*#.*//' | cut -d= -f2 | tr -d '\r '
}

# Function to get all Orchestrator IPs
get_orchestrator_ips() {
    grep -E '^ORCHESTRATOR_[0-9]+_IP' .env | sed 's/[[:space:]]*#.*//' | cut -d= -f2 | tr -d '\r '
}

# Function to get all Internal IPs (Legacy support for SERVER_X_IP)
get_legacy_ips() {
    grep -E '^SERVER[0-9]+_IP' .env | sed 's/[[:space:]]*#.*//' | cut -d= -f2 | tr -d '\r '
}

# Function to get all unique cluster IPs
get_all_cluster_ips() {
    (get_worker_ips; get_orchestrator_ips; get_legacy_ips) | sort -u
}

# Function to get the Master Orchestrator (Server 1) Management IP
get_master_mgmt_ip() {
    echo "${SERVER1_MGMT_IP:-100.111.4.101}"
}

# Function to get the Master Orchestrator (Server 1) Internal IP
get_master_internal_ip() {
    echo "${ORCHESTRATOR_1_IP:-192.168.0.237}"
}

# Function to get Management IPs (for laptop -> server access)
get_mgmt_ips() {
    local mgmt_ips=$(grep -E '^SERVER[0-9]+_MGMT_IP' .env | sed 's/[[:space:]]*#.*//' | cut -d= -f2 | tr -d '\r ')
    if [ -z "$mgmt_ips" ]; then
        # Fallback to standard internal IPs if MGMT IPs are not defined
        get_all_cluster_ips
    else
        echo "$mgmt_ips"
    fi
}

# Check if a node is online
is_node_online() {
    local node=$1
    if ping -c 1 -W 2 "$node" > /dev/null 2>&1; then
        return 0
    else
        return 1
    fi
}

# SSH Options for project key and non-interactive use
# Prefers ed25519 key, falls back to id_rsa for backward compatibility
SSH_KEY=""
if [ -f ./id_ed25519 ]; then
    SSH_KEY="./id_ed25519"
elif [ -f ./id_rsa ]; then
    SSH_KEY="./id_rsa"
fi

SSH_OPTS="-o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null"
if [ -n "$SSH_KEY" ]; then
    SSH_OPTS="$SSH_OPTS -i $SSH_KEY"
fi

export SSH_OPTS
