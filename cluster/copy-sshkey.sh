#!/bin/bash
set -e

# ==============================================================================
# DedupCloud: SSH Key Distribution
# ==============================================================================
# Distributes the project ed25519 key pair to all cluster nodes for
# inter-node trust. Uses sshpass with root passwords you fill in below for bootstrapping.
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
source "$PROJECT_ROOT/scripts/utils.sh"

# Password Map
declare -A ROOT_PASSWORDS
ROOT_PASSWORDS["192.168.0.237"]="CHANGEME"
ROOT_PASSWORDS["192.168.0.80"]="CHANGEME"
ROOT_PASSWORDS["192.168.0.154"]="CHANGEME"
ROOT_PASSWORDS["192.168.0.9"]="CHANGEME"
ROOT_PASSWORDS["192.168.0.191"]="CHANGEME"
ROOT_PASSWORDS["192.168.0.83"]="CHANGEME"

CLUSTER_IPS=($(get_all_cluster_ips))
ALIVE_NODES=()

echo "Checking node connectivity..."
for node in "${CLUSTER_IPS[@]}"; do
    if is_node_online "$node"; then
        echo "[ONLINE] $node"
        ALIVE_NODES+=("$node")
    else
        echo "[OFFLINE] $node - skipping"
    fi
done

if [ ${#ALIVE_NODES[@]} -eq 0 ]; then
    echo "ERROR: No nodes online. Aborting."
    exit 1
fi

# Generate ed25519 key if not exists
if [ ! -f "$PROJECT_ROOT/id_ed25519" ]; then
    echo "Generating new ed25519 key pair..."
    ssh-keygen -t ed25519 -f "$PROJECT_ROOT/id_ed25519" -N "" -q
    chmod 600 "$PROJECT_ROOT/id_ed25519"
fi

# Maintain id_rsa for backward compatibility
cp "$PROJECT_ROOT/id_ed25519" "$PROJECT_ROOT/id_rsa"
cp "$PROJECT_ROOT/id_ed25519.pub" "$PROJECT_ROOT/id_rsa.pub"

NEW_PUB=$(cat "$PROJECT_ROOT/id_ed25519.pub")
NEW_PRIV=$(cat "$PROJECT_ROOT/id_ed25519")

echo ""
echo "Deploying public key to all alive nodes..."
for node in "${ALIVE_NODES[@]}"; do
    pass="${ROOT_PASSWORDS[$node]}"
    if [ -z "$pass" ]; then
        echo "[WARN] No password mapped for $node, skipping."
        continue
    fi

    sshpass -p "$pass" ssh -o StrictHostKeyChecking=no root@$node "
        mkdir -p /root/.ssh
        echo '$NEW_PUB' >> /root/.ssh/authorized_keys
        chmod 600 /root/.ssh/authorized_keys
    " > /dev/null 2>&1 && echo "[OK] Public key deployed to $node" || echo "[FAIL] $node"
done

echo ""
echo "Deploying private key for inter-node trust..."
for node in "${ALIVE_NODES[@]}"; do
    pass="${ROOT_PASSWORDS[$node]}"
    if [ -z "$pass" ]; then continue; fi

    sshpass -p "$pass" ssh -o StrictHostKeyChecking=no root@$node "
        mkdir -p /root/.ssh
        cat > /root/.ssh/id_ed25519 <<'KEYEOF'
$NEW_PRIV
KEYEOF
        chmod 600 /root/.ssh/id_ed25519
        cp /root/.ssh/id_ed25519 /root/.ssh/id_rsa
        chmod 600 /root/.ssh/id_rsa
        cat > /root/.ssh/config <<'CFGEOF'
Host *
    StrictHostKeyChecking no
    UserKnownHostsFile /dev/null
    LogLevel ERROR
CFGEOF
        chmod 600 /root/.ssh/config
    " > /dev/null 2>&1 && echo "[OK] Private key deployed to $node" || echo "[FAIL] $node"
done

echo ""
echo "Key distribution complete."
