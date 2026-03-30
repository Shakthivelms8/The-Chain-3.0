#!/bin/bash

ZONE_NAME="thechain.site"
RECORD_NAME="thechain.site"
API_TOKEN="cJ0PZRHKzH4ZJP9ku3NifjS7xSfp46j0whEm6GBV"

# Get current EC2 public IP
CURRENT_IP=$(curl -s http://checkip.amazonaws.com)

# Get Zone ID
ZONE_ID=$(curl -s -X GET "https://api.cloudflare.com/client/v4/zones?name=$ZONE_NAME" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H "Content-Type: application/json" | jq -r '.result[0].id')

# Get DNS Record info
RECORD_INFO=$(curl -s -X GET "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records?name=$RECORD_NAME" \
  -H "Authorization: Bearer $API_TOKEN" \
  -H "Content-Type: application/json")

RECORD_ID=$(echo $RECORD_INFO | jq -r '.result[0].id')
DNS_IP=$(echo $RECORD_INFO | jq -r '.result[0].content')

# Compare IPs
if [ "$CURRENT_IP" = "$DNS_IP" ]; then
  echo "No update needed. IP unchanged: $CURRENT_IP"
else
  echo "IP changed: $DNS_IP → $CURRENT_IP"

  PROXIED=$(echo $RECORD_INFO | jq -r '.result[0].proxied')
  curl -s -X PUT "https://api.cloudflare.com/client/v4/zones/$ZONE_ID/dns_records/$RECORD_ID" \
    -H "Authorization: Bearer $API_TOKEN" \
    -H "Content-Type: application/json" \
    --data "{\"type\":\"A\",\"name\":\"$RECORD_NAME\",\"content\":\"$CURRENT_IP\",\"ttl\":120,\"proxied\":$PROXIED}"

  echo "DNS updated to $CURRENT_IP"
fi
