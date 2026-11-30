#!/bin/bash
set -e

# Load .env variables
if [ -f .env ]; then
  export $(grep -v '^#' .env | sed 's/[[:space:]]*#.*//' | xargs -d '\n')
  # Use MGMT IPs for laptop -> server management
  MGMT_NODES=($(grep -E '^SERVER[0-9]+_MGMT_IP' .env | sed 's/[[:space:]]*#.*//' | cut -d= -f2 | tr -d '\r '))
  # Fallback to standard SERVER_IP if MGMT not found
  if [ ${#MGMT_NODES[@]} -eq 0 ]; then
    MGMT_NODES=($(grep -E '^SERVER[0-9]+_IP' .env | sed 's/[[:space:]]*#.*//' | cut -d= -f2 | tr -d '\r '))
  fi
fi

# Fallback if no nodes found or .env missing
if [ ${#MGMT_NODES[@]} -eq 0 ]; then
    MGMT_NODES=("100.111.4.101" "100.111.4.103" "100.111.4.104" "100.111.4.106" "100.111.4.108" "100.111.4.114")
fi

ALIVE_NODES=()

echo "Checking node connectivity (via Management Network)..."
for node in "${MGMT_NODES[@]}"; do
    if ping -c 1 -W 2 "$node" > /dev/null 2>&1; then
        echo "[ONLINE] $node"
        ALIVE_NODES+=("$node")
    else
        echo "[OFFLINE] $node - skipping"
    fi
done

if [ ${#ALIVE_NODES[@]} -eq 0 ]; then
    echo "ERROR: No nodes are online. Cannot install dependencies."
    exit 1
fi

# List of required dependencies
DEPENDENCIES=("build-essential" "openmpi-bin" "libopenmpi-dev" "libssl-dev" "rsync" "git" "ssh")

echo ""
echo "Starting dependency check and installation on alive nodes..."

for node in "${ALIVE_NODES[@]}"; do
    echo "-------------------------------------------------------"
    echo "Processing node: $node"
    echo "-------------------------------------------------------"
    
    # Check if we can SSH into the node
    if ! ssh -o BatchMode=yes -o ConnectTimeout=5 -o StrictHostKeyChecking=no root@$node "exit" 2>/dev/null; then
        echo "[ERROR] Cannot SSH into $node. Please ensure SSH keys are copied using copy-sshkey.sh"
        continue
    fi

    ssh -o StrictHostKeyChecking=no root@$node "
        echo 'Updating package list...'
        apt-get update -qy

        for dep in ${DEPENDENCIES[*]}; do
            if dpkg -s \$dep >/dev/null 2>&1; then
                echo \"[OK] \$dep is already installed\"
            else
                echo \"[INSTALLING] \$dep...\"
                apt-get install -y \$dep
            fi
        done
        
        echo 'Node $node is ready.'
    "
done

echo ""
echo "Cluster dependency installation complete."
