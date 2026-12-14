#!/usr/bin/env python3
"""build docs/assets/architecture.svg from the official aws architecture icon package.

usage: python3 tools/diagram/build_diagram.py [--icons DIR] [--out FILE]

stdlib only. each icon svg is inlined unmodified as a nested <svg> at the native 48 or 32 px size. only the
element ids, with their references, are prefixed, so ids stay unique across icons. the output has no
external references, no animation. the card is opaque white, so the text colors read the same in
github light, dark mode.
"""

import argparse
import html
import re
import sys
from pathlib import Path

W, H = 1400, 780
INK = "#232f3e"
ARROW = "#545b64"
ORANGE = "#ff9900"
RULE = "#d5dbdb"
SANS = "system-ui, -apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ICONS = Path.home() / ".local/state/kiro-core/blender-on-aws/icons"
DEFAULT_OUT = ROOT / "docs/assets/architecture.svg"

SVC = "Architecture-Service-Icons_07312026"
GRP = "Architecture-Group-Icons_07312026"


class Icons:
    """loads icon files, returns them as nested svg elements with unique ids."""

    def __init__(self, base):
        self.base = Path(base)
        self.count = 0

    def service(self, category, name, size=48):
        path = self.base / SVC / f"Arch_{category}" / "48" / f"Arch_{name}_48.svg"
        return self._load(path, size)

    def group(self, file_name, size=32):
        return self._load(self.base / GRP / f"{file_name}.svg", size)

    def _load(self, path, size):
        if not path.is_file():
            sys.exit(f"missing icon: {path}")
        text = path.read_text(encoding="utf-8")
        head = re.search(r"<svg\b[^>]*\bviewBox=\"([^\"]+)\"[^>]*>", text)
        if not head:
            sys.exit(f"no viewBox in {path}")
        body = text[head.end() : text.rindex("</svg>")]
        body = re.sub(r"<title>.*?</title>", "", body, flags=re.S)
        self.count += 1
        prefix = f"i{self.count}-"
        ids = set(re.findall(r"\bid=\"([^\"]+)\"", body))
        mapping = {i: prefix + re.sub(r"[^A-Za-z0-9_-]", "-", i) for i in ids}
        body = re.sub(
            r"(id=\"|url\(#|href=\"#)([^\"\)]+)",
            lambda m: m.group(1) + mapping.get(m.group(2), m.group(2)),
            body,
        )
        return (head.group(1), size, body)


def place(icon, x, y):
    vb, size, body = icon
    return f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{vb}" overflow="hidden">{body}</svg>'


def esc(s):
    return html.escape(s, quote=False)


def text(x, y, s, size=13, weight=None, anchor=None, fill=INK, mono=False):
    attrs = [f'x="{x}"', f'y="{y}"', f'font-size="{size}"', f'fill="{fill}"']
    attrs.append(f'font-family="{MONO if mono else SANS}"')
    if weight:
        attrs.append(f'font-weight="{weight}"')
    if anchor:
        attrs.append(f'text-anchor="{anchor}"')
    return f"<text {' '.join(attrs)}>{esc(s)}</text>"


def lines(x, y, items, step=16, **kw):
    return "\n".join(text(x, y + i * step, s, **kw) for i, s in enumerate(items))


def instance(x, y, w, h, rx=8, fill="none", stroke=RULE, dash=None, sw=1):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
    )


def arrow(d, dashed=False):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return (
        f'<path d="{d}" fill="none" stroke="{ARROW}" stroke-width="1.6"{dash} '
        f'marker-end="url(#head)"/>'
    )


def tag(x, y, s, size=11, anchor="start"):
    """label with a white backing so a border line behind the label does not cut the text."""
    w = round(len(s) * size * 0.56) + 6
    left = x - w // 2 if anchor == "middle" else x - 3
    return (
        f'<rect x="{left}" y="{y - size + 2}" width="{w}" height="{size + 3}" fill="#ffffff"/>'
        + text(x, y, s, size=size, anchor=anchor if anchor != "start" else None)
    )


def badge(cx, cy, n):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="11" fill="{ORANGE}" stroke="#ffffff" stroke-width="1.5"/>'
        + text(cx, cy + 4, str(n), size=12, weight="700", anchor="middle")
    )


def build(icons):
    ic = icons
    parts = []

    # card, title
    parts.append(
        f'<rect x="8" y="8" width="{W - 16}" height="{H - 16}" rx="16" fill="#ffffff" stroke="{RULE}" stroke-width="1"/>'
    )
    parts.append(text(40, 56, "blender on aws: architecture", size=20, weight="700"))

    # session: the machine or sandbox that runs bin/blender-ec2
    parts.append(instance(40, 90, 240, 380, rx=10, fill="#f7f8f8", stroke="#aab7b8"))
    parts.append(
        lines(
            160,
            116,
            ["operator machine or", "sandbox session"],
            size=13,
            weight="700",
            anchor="middle",
        )
    )
    parts.append(place(ic.service("Developer-Tools", "AWS-CloudShell"), 136, 150))
    parts.append(text(160, 218, "AWS CloudShell", size=12, anchor="middle"))
    parts.append(instance(56, 240, 208, 84, rx=6, fill=INK, stroke=INK))
    parts.append(
        text(
            160,
            274,
            "bin/blender-ec2",
            size=14,
            weight="700",
            anchor="middle",
            fill="#ffffff",
            mono=True,
        )
    )
    parts.append(
        text(
            160,
            298,
            "up put run get down",
            size=11,
            anchor="middle",
            fill="#d5dbdb",
            mono=True,
        )
    )
    parts.append(
        lines(
            56,
            356,
            ["every call names", "--profile, --region", "no ssh, no key pair"],
            size=12,
        )
    )

    # aws cloud, region groups
    parts.append(instance(340, 80, 1020, 632, rx=12, stroke=INK, sw=1.2))
    parts.append(place(ic.group("AWS-Cloud_32"), 352, 88))
    parts.append(text(398, 110, "AWS cloud", size=13, weight="700"))
    parts.append(instance(370, 140, 960, 460, rx=10, stroke="#00a4a6", dash="7 5", sw=1.2))
    parts.append(place(ic.group("Region_32"), 378, 146))
    parts.append(text(418, 166, "region us-west-2", size=13, weight="700"))

    # default vpc, public subnet
    parts.append(instance(470, 320, 550, 250, rx=8, stroke="#248814", sw=1.2))
    parts.append(place(ic.group("Virtual-private-cloud-VPC_32"), 478, 326))
    parts.append(text(516, 347, "default vpc", size=12, weight="700"))
    parts.append(
        instance(490, 356, 510, 200, rx=6, fill="#f1f8ea", stroke="#7aa116", sw=1.2)
    )
    parts.append(place(ic.group("Public-subnet_32"), 500, 362))
    parts.append(text(538, 383, "public subnet", size=12, weight="700"))

    # systems manager, in the region outside the vpc
    parts.append(place(ic.service("Management-Tools", "AWS-Systems-Manager"), 400, 276))
    parts.append(
        lines(
            424,
            340,
            ["AWS Systems", "Manager", "run command"],
            step=14,
            size=11,
            anchor="middle",
        )
    )

    # amazon ec2 gpu instance
    parts.append(place(ic.service("Compute", "Amazon-EC2"), 520, 408))
    parts.append(text(544, 476, "Amazon EC2", size=12, anchor="middle", weight="700"))
    parts.append(
        lines(
            588,
            420,
            [
                "g5.2xlarge spot, persistent, stop on interruption",
                "nvidia a10g, 24 gb",
                "blender 5.2 headless: cycles optix, eevee vulkan",
                "no inbound rules",
            ],
            step=18,
            size=13,
        )
    )

    # amazon s3 bucket. both roles read, write the prefix
    parts.append(
        place(ic.service("Storage", "Amazon-Simple-Storage-Service"), 1080, 176)
    )
    parts.append(text(1104, 244, "Amazon S3", size=12, anchor="middle", weight="700"))
    parts.append(
        lines(
            1040,
            272,
            [
                "prefix blender-ec2/<job>/",
                "in.tar.gz: driver puts, instance gets",
                "out.tar.gz: instance puts, driver gets",
                "read, written by both sides",
            ],
            step=18,
            size=11,
            mono=True,
        )
    )

    # optional side panel, dashed, not in the run path
    parts.append(
        instance(1040, 400, 290, 190, rx=8, fill="#fbfbfb", stroke=ARROW, dash="5 4")
    )
    parts.append(
        text(1056, 420, "optional, not in the run path", size=12, weight="700")
    )
    parts.append(
        place(ic.service("Application-Integration", "Amazon-EventBridge"), 1056, 430)
    )
    parts.append(
        lines(1080, 496, ["Amazon", "EventBridge"], step=14, size=11, anchor="middle")
    )
    parts.append(arrow("M1112 454 H1160"))
    parts.append(place(ic.service("Compute", "AWS-Lambda"), 1168, 430))
    parts.append(
        lines(
            1192,
            496,
            ["AWS Lambda", "stop-idle-instance"],
            step=14,
            size=11,
            anchor="middle",
        )
    )
    parts.append(text(1056, 548, "schedule runs the lambda, which calls", size=11))
    parts.append(text(1056, 562, "ssm, then ec2 stop. an aws sam template", size=11))
    parts.append(text(1056, 576, "deploys the stopper (optional).", size=11))

    # iam, global, in the cloud group: two roles
    parts.append(
        place(
            ic.service("Security-Identity", "AWS-Identity-and-Access-Management"),
            372,
            626,
        )
    )
    parts.append(
        lines(
            428,
            644,
            ["AWS Identity and", "Access Management"],
            step=16,
            size=12,
            weight="700",
        )
    )
    parts.append(instance(560, 618, 340, 84, rx=8, fill="#ffffff", stroke="#aab7b8"))
    parts.append(text(574, 638, "driver role (the session)", size=12, weight="700"))
    parts.append(
        lines(
            574,
            656,
            [
                "start, stop, send-command on tag gpu-pool=true",
                "get, put on the s3 prefix",
            ],
            step=16,
            size=11,
        )
    )
    parts.append(instance(920, 618, 410, 84, rx=8, fill="#ffffff", stroke="#aab7b8"))
    parts.append(text(934, 638, "instance role", size=12, weight="700"))
    parts.append(
        lines(
            934,
            656,
            ["AmazonSSMManagedInstanceCore", "get, put on the s3 prefix"],
            step=16,
            size=11,
        )
    )

    # numbered arrows, session to targets, then back
    parts.append(arrow("M280 196 H1080"))  # 2 put in.tar.gz, session to s3
    parts.append(arrow("M1080 214 H280"))  # 4 get out.tar.gz, s3 to session
    parts.append(arrow("M280 300 H400"))  # 3 ssm send-command
    parts.append(arrow("M280 420 H520"))  # 1 start-instances
    parts.append(arrow("M280 448 H520"))  # 5 stop-instances
    parts.append(badge(420, 196, 2))
    parts.append(text(440, 186, "put in.tar.gz", size=11))
    parts.append(badge(720, 214, 4))
    parts.append(text(740, 234, "get out.tar.gz", size=11))
    parts.append(badge(340, 300, 3))
    parts.append(tag(340, 286, "ssm send-command", anchor="middle"))
    parts.append(badge(300, 420, 1))
    parts.append(tag(318, 410, "start-instances"))
    parts.append(badge(300, 448, 5))
    parts.append(tag(318, 462, "stop-instances"))

    # footer
    parts.append(
        text(
            40,
            748,
            "outbound only: ssm, s3 traffic leaves the instance over the subnet default route. nothing connects in: "
            "no inbound rules, no key pair, no ssh.",
            size=13,
        )
    )

    defs = (
        "<defs>"
        f'<marker id="head" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M0 0 L10 5 L0 10 z" fill="{ARROW}"/></marker>'
        "</defs>"
    )
    head = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-labelledby="title desc">'
        '<title id="title">blender on aws architecture</title>'
        '<desc id="desc">one gpu instance in a default vpc public subnet, driven over aws systems manager '
        "with amazon s3 from an operator session. iam roles keep the sides apart. an optional schedule stops the instance.</desc>"
    )
    return head + defs + "\n".join(parts) + "</svg>\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--icons",
        type=Path,
        default=DEFAULT_ICONS,
        help="unzipped aws architecture icon package",
    )
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="svg file to write")
    args = ap.parse_args(argv)
    # the icon files carry trailing spaces; strip them so the svg passes git diff --check
    svg = "\n".join(line.rstrip() for line in build(Icons(args.icons)).split("\n"))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(svg, encoding="ascii")
    print(f"wrote {args.out} ({len(svg.encode('ascii'))} bytes)")


if __name__ == "__main__":
    main()
