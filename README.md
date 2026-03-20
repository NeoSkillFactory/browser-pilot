# browser-pilot

![Audit](https://img.shields.io/badge/audit%3A%20PASS-brightgreen) ![License](https://img.shields.io/badge/license-MIT-blue) ![OpenClaw](https://img.shields.io/badge/OpenClaw-skill-orange)

> Controls Chrome browser via mouse and keyboard automation to perform human-like browsing, form filling, and site navigation without manual interven

## Usage

```bash
# First-time setup
bash scripts/install.sh

# Run actions via CLI argument
python3 scripts/browser.py --actions '{"actions": [{"type": "goto", "url": "https://example.com"}]}'

# Run actions via stdin
echo '{"actions": [{"type": "goto", "url": "https://example.com"}]}' | python3 scripts/browser.py

# With saved cookies
python3 scripts/browser.py --cookies ~/.local/share/browser-pilot/sessions/example.json \
  --actions '{"actions": [{"type": "goto", "url": "https://example.com/dashboard"}]}'
```

## Installation

### OpenClaw (recommended)

Copy the skill into your OpenClaw skills directory:

```bash
git clone https://github.com/NeoSkillFactory/browser-pilot.git
cp -r browser-pilot ~/.openclaw/skills/browser-pilot
```

### Standalone

```bash
git clone https://github.com/NeoSkillFactory/browser-pilot.git
cd browser-pilot
npm install
```

## License

MIT © NeoSkillFactory
