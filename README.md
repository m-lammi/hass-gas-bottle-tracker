# Gas Bottle Tracker for Home Assistant

Home Assistant integration and Lovelace card for tracking twin LPG gas
bottles — estimated level, switch/order/refill workflow, and reorder
reminders. No sensors required.

Built for the common Australian twin 45 kg bottle setup with a changeover
regulator, but works for any two-bottle arrangement.

## How it works

You tap three things, on the card or via buttons/services:

1. **Switch bottles** — when the changeover flips. The old bottle is marked
   empty, the new one starts its clock assumed full, and you get a
   notification to order a replacement. An **Undo switch** button appears
   for 5 minutes in case of an accidental tap.
2. **Mark ordered** — when you've ordered the replacement. Stops the daily
   9 am order reminder.
3. **Mark refilled** — when the new bottle arrives. It becomes the full
   reserve without switching.

The tracker learns how long your bottles actually last (first completed
bottle sets the baseline, later ones blend in at 30%) and predicts the
empty and order-by dates. A daily 9 am check reminds you to order, warns
when a delivery is overdue, and flags an approaching switch.

Estimated level is time-based, not measured — seasonal usage (winter
heating vs summer) will skew it. The learned duration adapts over time.

## Installation

### HACS (recommended)

1. HACS → ⋮ → Custom repositories → add
   `https://github.com/m-lammi/hass-gas-bottle-tracker`, type **Integration**.
2. Install **Gas Bottle Tracker**, restart Home Assistant.
3. Settings → Devices & services → Add integration → **Gas Bottle Tracker**.
   Optionally set a notify service (e.g. `notify.mobile_app_your_phone`)
   for switch and reorder alerts; persistent notifications are always sent.
   Setup then asks for your current state: which bottle is active, and
   either the date of the last delivery (assumed full then) or an
   approximate level % — run the hot water for a few minutes and feel for
   the cold line on the bottle if you're not sure.

### Manual

Copy `custom_components/gas_bottle_tracker` into your Home Assistant
`config/custom_components/` folder, restart, then add the integration as
above.

## The card

The integration registers the card automatically. Add it to a dashboard:

```yaml
type: custom:gas-bottle-card
grid_options:
  rows: auto
  columns: 12
```

The card shows both bottles in a 3D diorama scene with a level fill
dynamic to the estimated percentage, the changeover lever pointing at
the active bottle, and leader-line labels for each bottle. Day and night
scenes follow the sun by default (`mode: auto | theme | day | night`).
Optional day count / predicted empty / order-by stats (`show_dates: true`)
and controls (`show_buttons: false` to hide) sit below the scene. Every
control is two-tap-to-confirm. The fill turns amber under 25% and red
under 10%; empty and on-order bottles are labelled.

## Entities and services

Sensors: estimated percent remaining, days in use, predicted empty date,
order by date, reserve status, last bottle duration, bottles completed.
Binary sensors: order needed, undo switch available. Buttons, selects,
numbers, datetimes and a learn toggle let you correct state manually.

Services: `gas_bottle_tracker.switch_bottles`, `.mark_ordered`,
`.mark_refilled`, `.undo_switch`.

## Licence

MIT
