# Third-party notices: hyperframes-kinetic

| Component | Version | Licence | Commercial / YouTube | Source |
|---|---|---|---|---|
| HyperFrames CLI (`hyperframes` on npm) | 0.10.33 | Apache-2.0 | Yes | https://github.com/heygen-com/hyperframes |
| GSAP | 3.15.0, sha256 `92bb9a96476f983d212a2bc4f54c889039c1696dd4461d40a736860938570fbb` | GreenSock Standard License, no charge | Yes (the licence only forbids building a competing visual animation tool) | https://gsap.com/standard-license |
| Inter (Debian `fonts-inter`) | system package | SIL Open Font License 1.1 | Yes, also embedded in video | https://github.com/rsms/inter |
| Chrome headless shell (Playwright build) | preinstalled | BSD-3-Clause and others | Renderer only, not shipped | https://www.chromium.org |

Not installed on purpose: HyperFrames' own agent skills (`/hyperframes`, `media-use`, `reverse-any-video`,
`style-sampling`), `npx hyperframes@latest`, registry blocks with commercial fonts, HyperFrames Pro templates.
Telemetry (PostHog) is switched off by `HYPERFRAMES_NO_TELEMETRY=1` in `scripts/hf.sh`.

The scripts in this folder (`kinetic.py`, `hf.sh`, `install.sh`, `vendor.sh`, `finish.sh`, the example) were
written for this project and may be used and changed freely.
