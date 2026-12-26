<div align="center">

<img src="custom_components/panasonic_iaq/brand/icon.png" width="128" alt="">

# Panasonic IAQ for Home Assistant

*Local control of Panasonic IAQ Portal for HVAC (heating, ventilation, and air conditioning).*

</div>

<hr/>

<p align="center">English | <a href="README_JA.md">日本語</a></p>

This integration lets you control a Panasonic whole-house air conditioning system from Home
Assistant. It talks to the controller's own web page, the IAQ Portal, on your local network. You do
not need ECHONET Lite.

I am not connected with Panasonic, and Panasonic does not support this project.

Names and states are shown in English or Japanese, following your Home Assistant language.

## Network setup

> [!WARNING]
> Home Assistant and the IAQ Portal have to be on the same local network. Home Assistant connects
> straight to the portal over plain HTTP. It will not work through a reverse proxy.

## Tested devices

| Model | Firmware |
| --- | --- |
| Panasonic FY-SSC30 | Ver.1.40L-01 |

If you have tried another model or firmware,
[please tell me how it went](https://github.com/LKay/ha-panasonic-iaq/issues/new?template=device_report.yml).

## What you need

- Home Assistant 2026.12 or newer
- The address of the portal (it helps to give the controller a fixed IP address)
- The password shown on the controller

## Installation

### From the Marketplace (formerly HACS)

[![Add repository to Home Assistant](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=LKay&repository=ha-panasonic-iaq&category=integration)

Click the button, or add the repository by hand:

1. Open **Settings > Marketplace** and choose **Add from link** in the top right corner.
2. Paste `https://github.com/LKay/ha-panasonic-iaq` and choose **Add**. If it asks for a type, pick
   **Integration**.
3. Find **Panasonic IAQ** in the **Marketplace** and download it.
4. Restart Home Assistant.

You need to be an administrator and have GitHub connected. The Marketplace only installs published
releases.

### Without the Marketplace

1. Download `panasonic_iaq.zip` from the
   [latest release](https://github.com/LKay/ha-panasonic-iaq/releases/latest).
2. Unpack it into `custom_components/panasonic_iaq` in your Home Assistant configuration folder.
3. Restart Home Assistant.

## Setup

Go to **Settings > Devices & services > Add integration** and pick **Panasonic IAQ**. Enter the address of
the portal and the password.

If you have more than one controller, add the integration again for each. When a password changes,
Home Assistant will ask you for the new one.

## What you get

| Entity | What it does |
| --- | --- |
| Main thermostat | Sets the target temperature and switches between auto, heat, cool and off. Off stops the air conditioning in the whole house. The portal does not report a measured temperature. |
| Zones and rooms | Each one is set relative to the main temperature: lowest (-2), low (-1), medium (0), high (+1) or highest (+2). Heating and cooling are remembered separately. |
| Operation mode | Auto, Auto - ECO or manual. Auto - ECO needs a saving schedule set up on the portal. |
| Away mode | Turns away mode on or off. |
| Away duration | How long away mode lasts, 2 to 12 hours. |
| Cooling and heating start | The month and day when auto mode changes over, every year. |
| Sound and screen brightness | Settings of the controller itself. |
| Climate state | Heating, cooling or stopped. |
| Connectivity | Whether the portal answered the last time. |
| Model, device ID and firmware version | Information about your controller. |

Home Assistant reads the state about every 3 seconds. Zones, rooms, season dates and device
information are only read when the integration starts, so reload it if you change them on the portal.

## Problems

- **It cannot connect.** Check that `http://<address>/iaq/login` opens from the same network, and that
  the clock on the controller is right. After several wrong passwords the portal refuses logins for 10
  minutes.
- **It says another device is using the portal.** Wait about 2 minutes and try again.
- **Zones and rooms cannot be changed.** They follow the main unit, so it has to be heating or
  cooling.

For anything else, [open an issue](https://github.com/LKay/ha-panasonic-iaq/issues) and add the Home
Assistant log. Please remove passwords and addresses first.

## Removal

Delete the entry under **Settings > Devices & services**, remove the download in the Marketplace (or
delete the folder) and restart Home Assistant.

## Contributing

Bug reports, device reports and pull requests are welcome.

- For a bigger change, open an issue first so we can talk about it.
- Keep changes small. The rules in [AGENTS.md](AGENTS.md) are for people too.
- Write commit messages and pull request titles as
  [Conventional Commits](https://www.conventionalcommits.org/). The changelog is built from them.
- Add or update tests. Never send test commands to a controller that is not yours.
- Do not commit or post passwords, addresses, session tokens or unedited pages from a portal.

## Development

You need [uv](https://docs.astral.sh/uv/), which also installs the right Python. You only need
[Node.js](https://nodejs.org/) for agent skills.

```bash
git clone https://github.com/LKay/ha-panasonic-iaq.git
cd ha-panasonic-iaq
uv sync
uv run ruff check
uv run ruff format --check
uv run pytest
```

The tests run Home Assistant against a fake portal, so you do not need a controller. To try a change
in your own Home Assistant, copy `custom_components/panasonic_iaq` into its `custom_components`
folder and restart it.

The code is in `custom_components/panasonic_iaq`. `api.py` talks to the portal, `coordinator.py`
reads it regularly, and each type of entity has its own file. How the portal works is written down in
[docs/portal.md](docs/portal.md).

Translations are in `translations/en.json` and `translations/ja.json`. When you change this README,
update the [Japanese one](README_JA.md) too.

### Agent skills

Coding agents follow [AGENTS.md](AGENTS.md). Skills are in `.agents/skills`, and `.claude/skills`
has links to them for Claude Code. `ha-integration-knowledge` belongs to this repository. The others
are listed in `skills-lock.json`, are not committed, and are installed with:

```bash
npx skills install
```

To add a skill of your own to the repository, put it in the same place and list it in `.gitignore`.

## License

[MIT](LICENSE)
