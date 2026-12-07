#!/bin/bash
# libtrack-info.sh - skrip bash sederhana untuk memantau server EC2 LibTrack
# Pemakaian: chmod +x libtrack-info.sh && ./libtrack-info.sh
echo "=============================================="
echo " LibTrack - Info Server  ($(date '+%Y-%m-%d %H:%M:%S'))"
echo "=============================================="
echo "Hostname      : $(hostname)"
echo "OS            : $(. /etc/os-release && echo "$PRETTY_NAME")"
echo "Kernel        : $(uname -r)"
echo "Uptime        : $(uptime -p)"
echo "CPU (vCPU)    : $(nproc)"
echo "Load average  : $(cut -d' ' -f1-3 /proc/loadavg)"
echo "RAM           : $(free -m | awk '/Mem:/ {printf "%s MB terpakai dari %s MB (%.0f%%)", $3, $2, $3/$2*100}')"
echo "Disk (/)      : $(df -h / | awk 'NR==2 {print $3" terpakai dari "$2" ("$5")"}')"
# Metadata EC2 (IMDSv2)
TOKEN=$(curl -s -m 2 -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60")
if [[ "$TOKEN" =~ ^[A-Za-z0-9_=-]+$ ]]; then
  md() { curl -s -m 2 -H "X-aws-ec2-metadata-token: $TOKEN" "http://169.254.169.254/latest/meta-data/$1"; }
  echo "Instance ID   : $(md instance-id)"
  echo "Instance type : $(md instance-type)"
  echo "AZ            : $(md placement/availability-zone)"
  echo "IP publik     : $(md public-ipv4)"
fi
echo "----------------------------------------------"
for svc in nginx libtrack; do
  printf "Service %-8s: %s\n" "$svc" "$(systemctl is-active $svc 2>/dev/null || echo 'tidak ada')"
done
CODE=$(curl -s -o /dev/null -w "%{http_code}" -m 3 http://127.0.0.1:5000/health)
echo "Health API    : HTTP $CODE $([ "$CODE" = "200" ] && echo '(OK)' || echo '(GAGAL)')"
