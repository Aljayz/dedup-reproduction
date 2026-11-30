#!/bin/bash
set -e

# Load .env variables
if [ -f .env ]; then
  MPI_NODES_RAW=$(grep "^MPI_NODES=" .env | cut -d= -f2 | tr -d '\r')
  IFS=',' read -ra ADDR <<< "$MPI_NODES_RAW"
  MASTER_NODE=${ADDR[0]}
else
  echo "Error: .env file not found."
  exit 1
fi

echo "-------------------------------------------------------"
echo "CLUSTER INTER-NODE TRUST DIAGNOSTIC"
echo "-------------------------------------------------------"
echo "Master Node: $MASTER_NODE"
echo "Testing if Master can reach Workers as root without password..."
echo "-------------------------------------------------------"

for worker in "${ADDR[@]}"; do
    echo -n "Checking $MASTER_NODE -> $worker... "
    
    # We SSH into the Master, and from there try to SSH into the Worker
    # We use the key that SHOULD be there (/root/.ssh/id_rsa)
    TRUST_CHECK=$(ssh -o BatchMode=yes -o StrictHostKeyChecking=no -i ./id_rsa root@$MASTER_NODE "ssh -o BatchMode=yes -o StrictHostKeyChecking=no -o ConnectTimeout=2 root@$worker hostname 2>&1" || echo "FAILED")
    
    if [[ "$TRUST_CHECK" == *"Permission denied"* ]] || [[ "$TRUST_CHECK" == "FAILED" ]]; then
        echo "❌ FAILED ($TRUST_CHECK)"
    else
        echo "✅ SUCCESS ($TRUST_CHECK)"
    fi
done

echo "-------------------------------------------------------"
echo "Diagnostic complete."
