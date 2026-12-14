#!/bin/bash
# one-time launch of a persistent spot blender gpu instance. run this script with an admin role, once.
# after this, day-to-day work only needs start, stop and ssm send-command (see bin/blender-ec2).
#
#   provision/launch.sh <profile> <region> <subnet-id> <instance-profile-name> [instance-type] [name]
#
# defaults: g5.xlarge, name blender-ec2. env MARKET=ondemand launches on-demand instead of persistent spot.
# env AMI_PARAM picks the image: the default is the nvidia deep learning base ami; for a cpu instance use
# AMI_PARAM=/aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-x86_64. env AMI=<ami-id> skips the
# parameter lookup, for roles without ssm:GetParameter. env PROJECT sets the Project tag (default blender-on-aws),
# for roles whose RunInstances allow names a required tag value. the subnet must give the instance a route out (a default subnet with a public
# ip, or a private subnet with nat) so first boot can download blender. no key pair and no inbound rules: the instance is
# reached only through ssm.
set -euo pipefail

if [ "$#" -lt 4 ]; then
  sed -n '2,10p' "$0"
  exit 2
fi
PROFILE="$1" REGION="$2" SUBNET="$3" INSTANCE_PROFILE="$4"
TYPE="${5:-g5.xlarge}" NAME="${6:-blender-ec2}"
HERE="$(cd "$(dirname "$0")" && pwd)"

AMI_PARAM="${AMI_PARAM:-/aws/service/deeplearning/ami/x86_64/base-oss-nvidia-driver-gpu-amazon-linux-2023/latest/ami-id}"
[ -n "${AMI:-}" ] || AMI=$(aws ssm get-parameter --profile "$PROFILE" --region "$REGION" --name "$AMI_PARAM" --query Parameter.Value --output text)
PROJECT="${PROJECT:-blender-on-aws}"
echo "ami ${AMI} (${AMI_PARAM})"
MARKET_OPTS=(--instance-market-options 'MarketType=spot,SpotOptions={SpotInstanceType=persistent,InstanceInterruptionBehavior=stop}')
[ "${MARKET:-spot}" = "ondemand" ] && MARKET_OPTS=()

aws ec2 run-instances --profile "$PROFILE" --region "$REGION" \
  --image-id "$AMI" --instance-type "$TYPE" --subnet-id "$SUBNET" \
  --iam-instance-profile "Name=${INSTANCE_PROFILE}" \
  "${MARKET_OPTS[@]}" \
  --block-device-mappings 'DeviceName=/dev/xvda,Ebs={VolumeSize=100,VolumeType=gp3,DeleteOnTermination=true}' \
  --metadata-options 'HttpTokens=required,HttpEndpoint=enabled' \
  --user-data "file://${HERE}/user-data.sh" \
  --tag-specifications "ResourceType=instance,Tags=[{Key=Name,Value=${NAME}},{Key=Project,Value=${PROJECT}},{Key=gpu-pool,Value=true}]" \
    "ResourceType=volume,Tags=[{Key=Name,Value=${NAME}},{Key=Project,Value=${PROJECT}}]" \
  --query 'Instances[0].InstanceId' --output text
