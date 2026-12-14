#!/bin/bash
# first-boot install for a blender instance on amazon linux 2023: the deep learning base oss nvidia driver ami for a gpu
# instance, or the plain amazon linux 2023 ami for a cpu instance.
# installs blender 5.2 lts under /opt, the x11 libraries, the gl libraries blender links against (no x server),
# the vulkan loader, the vulkan tools. then renders one probe frame on the gpu, writing the result to
# /root/blender-ec2-ready.
# cloud-init runs this as root once. the log is /var/log/blender-ec2-setup.log.
set -euo pipefail
exec > >(tee -a /var/log/blender-ec2-setup.log) 2>&1

BLENDER_VERSION="${BLENDER_VERSION:-5.2.5}"
BLENDER_SERIES="${BLENDER_VERSION%.*}"
BLENDER_DIR="/opt/blender-${BLENDER_VERSION}-linux-x64"

echo "setup start $(date -u +%FT%TZ)"

# libraries blender needs at load time even in background mode, plus the vulkan loader, the vulkan tools.
dnf install -y --setopt=install_weak_deps=False \
  libXi libXxf86vm libXfixes libXrender libXrandr libXinerama libXcursor libSM libICE libxkbcommon \
  mesa-libGL mesa-libEGL libglvnd-glx libglvnd-egl vulkan-loader vulkan-tools libwebp-tools xz tar git

if [ ! -x "${BLENDER_DIR}/blender" ]; then
  mkdir -p /opt/dl
  curl -fsSL -o "/opt/dl/blender-${BLENDER_VERSION}.tar.xz" \
    "https://download.blender.org/release/Blender${BLENDER_SERIES}/blender-${BLENDER_VERSION}-linux-x64.tar.xz"
  tar -xJf "/opt/dl/blender-${BLENDER_VERSION}.tar.xz" -C /opt
  rm -f "/opt/dl/blender-${BLENDER_VERSION}.tar.xz"
fi
ln -sfn "${BLENDER_DIR}/blender" /usr/local/bin/blender

mkdir -p /root/xdg /root/jobs
chmod 700 /root/xdg

cat >/etc/profile.d/blender-ec2.sh <<'EOF'
export HOME=/root
export XDG_RUNTIME_DIR=/root/xdg
export BLENDER="env -u DISPLAY /usr/local/bin/blender -b --factory-startup --gpu-backend vulkan --python-exit-code 1"
EOF

export HOME=/root XDG_RUNTIME_DIR=/root/xdg
if ! command -v nvidia-smi >/dev/null 2>&1; then
  # cpu instance: no gpu probe. one small cycles cpu frame proves blender loads, then renders.
  start=$(date +%s)
  /usr/local/bin/blender -b --factory-startup --python-exit-code 1 --python-expr "import bpy; s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=16; s.render.resolution_x=320; s.render.resolution_y=180; s.render.filepath='/root/probe.png'; bpy.ops.render.render(write_still=True)"
  echo "READY cpu blender=${BLENDER_VERSION} probe_seconds=$(($(date +%s) - start)) cores=$(nproc)" | tee /root/blender-ec2-ready
  sed -i 's/ --gpu-backend vulkan//' /etc/profile.d/blender-ec2.sh
  echo "setup end $(date -u +%FT%TZ)"
  exit 0
fi

# gpu instance probe: one eevee frame over vulkan while sampling the gpu. pass means the gpu did work.
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv,noheader | tee /root/gpu.txt
vulkaninfo --summary 2>/dev/null | grep -iE 'deviceName|driverName' | tee -a /root/gpu.txt || true
( for _ in 1 2 3 4 5 6 7 8; do nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader,nounits; sleep 1; done ) >/root/gpu-samples.txt &
SAMPLER=$!
start=$(date +%s)
env -u DISPLAY /usr/local/bin/blender -b --factory-startup --gpu-backend vulkan --python-exit-code 1 \
  --python-expr "import bpy; s=bpy.context.scene; s.render.engine='BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items} else 'BLENDER_EEVEE'; s.render.resolution_x=640; s.render.resolution_y=360; s.render.filepath='/root/probe.png'; bpy.ops.render.render(write_still=True)"
end=$(date +%s)
wait "$SAMPLER" || true
peak=$(awk -F', *' '{ if ($2 > m) m = $2 } END { print m + 0 }' /root/gpu-samples.txt)
if [ -s /root/probe.png ] && [ "$peak" -gt 50 ]; then
  echo "READY blender=${BLENDER_VERSION} probe_seconds=$((end - start)) gpu_peak_mib=${peak}" | tee /root/blender-ec2-ready
else
  echo "PROBE_FAILED probe_seconds=$((end - start)) gpu_peak_mib=${peak}" | tee /root/blender-ec2-ready
fi
echo "setup end $(date -u +%FT%TZ)"
