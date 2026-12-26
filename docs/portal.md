# Portal protocol

Worked out from the portal's own public scripts (`/javascripts/*.js`). Login, status
and the `/air` page were checked against a real portal. Commands and items marked **unverified**
were not.

HTTP only. Pages redirect to `/iaq/login` without a session, and `/api/*` returns 403.

## Login

`POST /iaq/login`, form encoded: `password` is the MD5 hex digest of the password and
`datetime` is the client clock in milliseconds. The session is a cookie. On success
the portal redirects to `/iaq/login/complete`. On failure the portal
redirects to `/iaq/login` with a query:

- `?failure`: wrong password
- `?limitation`: too many failures, blocked for about 10 minutes
- `?timediff`: the client and controller clocks differ too much

## Status

`GET /api/status?air=1` returns `{"iaq": {...}, "air": {...}}`. The portal polls it every 3
seconds. Fields used from `air`:

- `mode`: 0 auto, 1 auto save, 2 manual heat, 3 manual cool, 4 air conditioning stopped,
  5 system stopped
- `state`: 0 none, 1 cool, 2 heat
- `temperature`: the main target, `{"cool": n, "heat": n}`. There is no measured temperature
- `adjustInfoZone`, `adjustInfoRoom`: arrays by `data-index`, each `{"cool": n, "heat": n}`,
  where 0 to 4 means an offset of -2 to +2
- `odekake` (away): `enable`, `endtime` (null when off, otherwise format **unverified**), `odekakeTime` (hours, 2 to 12)

From `iaq`: `alarm` (sound, 0 or 1) and `brightness` (0 high, 1 medium, 2 low).

The season dates are only on `/air/setting/switchterm`, in selects with the names used to set them

The status has no names, and its arrays also hold unused rooms. The names and the indexes in use
are only on the `/air` page, on buttons with `data-zone`, `data-index` and `data-title`. The main
temperature limits are there too, in the inputs `temperatureCoolMin`, `temperatureCoolMax`,
`temperatureHeatMin` and `temperatureHeatMax`.

`/iaq/setting/version` has the model, device ID (機器ID) and firmware in `#modelName`, `#seqNo` and
`#firmVersion`.

## Commands

Every command needs `token`, the value of the `#token` input on a loaded page. API commands take
JSON and return 400 for a bad token and 401 while another device is operating the portal, which
clears after about 2 minutes. Form commands answer with a redirect, with `?tokenError` or
`?exclusive` for the same failures.

| Command | Request |
| --- | --- |
| Main temperature | `POST /api/air/temperature`, JSON `{"state", "temperature"}` |
| Offsets | `POST /api/air/operate/zone/temperature`, JSON `{"data": [{"isZone", "index", "state", "value"}]}` |
| Is a save schedule set? | `POST /api/air/setting/save/check`, JSON, returns `{"valid": bool}` |
| Operation mode | `POST /air/operate/mode`, form `opeMode` as in `mode` above |
| Start away with the preset hours | `POST /api/air/odekake/start`, JSON |
| Away duration | `POST /api/air/odekake/kantan/setting`, JSON `{"hour": "3"}` |
| Season dates | `POST /air/setting/switchterm`, form `coolMonth`, `coolDay`, `heatMonth`, `heatDay`; not the same day, no 29 February |
| Sound | `POST /api/iaq/setting/sound`, JSON `{"alarm": 0}` |
| Screen brightness | `POST /api/iaq/setting/brightness`, JSON `{"brightness": 0}` |
| End away | `POST /air/odekake/cancel`, form |

Whether `/air` still lists zones and rooms during away mode is **unverified**: the portal moves the
browser to `/air/odekake` then.
