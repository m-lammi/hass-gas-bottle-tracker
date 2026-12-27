// Gas Bottle Tracker Lovelace card. Served by the integration; add
// type: custom:gas-bottle-card to a dashboard. Artwork is embedded.
const CARD_VERSION = "1.0.5";
console.info(`gas-bottle-card ${CARD_VERSION}`);

const BOTTLES = {
  Left: { x0: 238, x1: 606 },
  Right: { x0: 633, x1: 1001 },
};
const Y_FULL = 712; // liquid surface at 100%
const Y_BOTTOM = 1563; // lowest point of the dished bottom
const Y_CURVE = 1509; // centre of the bottom ellipse (rx 184, ry 54)

class GasBottleCard extends HTMLElement {
  setConfig(config) {
    this._config = {
      image: IMAGE_LEFT,
      active_entity: "select.gas_bottle_tracker_active_bottle",
      left_status_entity: "select.gas_bottle_tracker_left_bottle_status",
      right_status_entity: "select.gas_bottle_tracker_right_bottle_status",
      percent_entity: "sensor.gas_bottle_tracker_estimated_percent_remaining",
      ...config,
    };
    if (String(this._config.image).includes("gas-bottles-cad-grey-bottom")) {
      this._config.image = IMAGE_LEFT;
    }
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
    this._armed = null;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  getCardSize() {
    return 10;
  }

  // Sections dashboards size cards by grid rows, not getCardSize.
  // "auto" lets the 4:5 scene set its own height.
  getGridOptions() {
    return { rows: "auto", columns: 12, min_columns: 6 };
  }

  _state(entity) {
    return this._hass?.states?.[entity]?.state;
  }

  _bottle(side) {
    const active = this._state(this._config.active_entity) || "Left";
    const status = this._state(
      side === "Left"
        ? this._config.left_status_entity
        : this._config.right_status_entity
    );
    const isActive = side === active;
    let pct;
    if (isActive) {
      pct = parseFloat(this._state(this._config.percent_entity));
      if (!Number.isFinite(pct)) pct = 0;
    } else if (status === "Full reserve") {
      pct = 100;
    } else {
      pct = 0; // Empty - order needed / Ordered
    }
    return { side, status, isActive, pct: Math.max(0, Math.min(100, pct)) };
  }

  _overlay(b) {
    const { x0, x1 } = BOTTLES[b.side];
    const cx = (x0 + x1) / 2;
    const yTop = Y_BOTTOM - ((Y_BOTTOM - Y_FULL) * b.pct) / 100;
    const labelY = Math.max(920, Math.min(1320, (yTop + Y_BOTTOM) / 2));
    // Rippled surface: static sine-wave top edge.
    const amp = b.pct >= 100 ? 6 : 10;
    const wavePath = (phase) => {
      const pts = [];
      for (let i = 0; i <= 32; i++) {
        const x = x0 + ((x1 - x0) * i) / 32;
        const y = yTop + amp * Math.sin((i / 32) * Math.PI * 8 + phase);
        pts.push(`${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`);
      }
      return pts.join(" ") + ` V ${Y_CURVE} A 184 54 0 0 1 ${x0} ${Y_CURVE} Z`;
    };
    const path = wavePath(0);
    const tone = b.pct < 10 ? "red" : b.pct < 25 ? "amber" : "cyan";
    const toneFill = {cyan:"rgba(8,145,178,0.35)",amber:"rgba(217,119,6,0.32)",red:"rgba(220,38,38,0.30)"}[tone];
    const toneStroke = {cyan:"#38e0ff",amber:"#fbbf24",red:"#f87171"}[tone];
    const fill =
      b.pct > 0
        ? `<path d="${path}" fill="${toneFill}">
           </path>
           <path d="${path}" fill="url(#hatch-${tone})">
           </path>
           <path d="${path}" fill="none" stroke="${toneStroke}" stroke-width="4">
           </path>`
        : "";
    const active = b.isActive
      ? `<circle cx="${cx - 78}" cy="${labelY + 52}" r="11" fill="#38e0ff"
           filter="url(#glow)"/>
         <text x="${cx - 52}" y="${labelY + 63}" class="active">ACTIVE</text>`
      : "";
    const statusLabel = b.status === "Empty - order needed" ? "EMPTY"
      : b.status === "Ordered" ? "ON ORDER" : "";
    const statusText = statusLabel
      ? `<text x="${cx}" y="${labelY + 63}" class="active" text-anchor="middle">${statusLabel}</text>` : "";
    return `${fill}
      <text x="${cx}" y="${labelY}" class="pct" text-anchor="middle">${Math.round(b.pct)}%</text>
      ${active}${statusText}`;
  }

  _changeover(activeSide) {
    const dir = activeSide === "Left" ? -1 : 1;
    const tipX = 620 + dir * 92;
    const baseX = 620 + dir * 18;
    return `<g filter="url(#glow)">
      <polygon points="${tipX},92 ${baseX},76 ${baseX},108"
               fill="#38e0ff"/>
      <rect x="${Math.min(620, baseX)}" y="86" width="18" height="12"
            fill="#38e0ff"/>
      <circle cx="620" cy="92" r="13" fill="#0a2a38"
              stroke="#38e0ff" stroke-width="4"/>
    </g>`;
  }

  _infoStrip(left, right) {
    const days = parseFloat(this._state("sensor.gas_bottle_tracker_days_in_use"));
    const predicted = this._state("sensor.gas_bottle_tracker_predicted_empty_date");
    const reserve = this._state("sensor.gas_bottle_tracker_reserve_status") || "";
    const parts = [];
    if (!Number.isNaN(days)) parts.push(`DAY ${Math.floor(days) + 1}`);
    if (predicted && !["unknown","unavailable"].includes(predicted)) {
      const d = new Date(predicted);
      if (!Number.isNaN(d)) parts.push("EMPTY ~" + d.toLocaleDateString("en-AU",{day:"numeric",month:"short"}).toUpperCase());
    }
    if (reserve) parts.push("RESERVE " + reserve.replace("Full reserve","FULL").replace("Empty - order needed","EMPTY").replace("Ordered","ON ORDER").toUpperCase());
    return parts.length ? `<div class="info">${parts.join(" · ")}</div>` : "";
  }

  _controls(left, right) {
    const statuses = [left.status, right.status];
    const buttons = [];
    if (this._state("binary_sensor.gas_bottle_tracker_undo_switch_available") === "on") {
      buttons.push({ id: "undo", label: "UNDO SWITCH", service: "undo_switch" });
    }
    buttons.push(
      { id: "switch", label: "SWITCH BOTTLES", service: "switch_bottles" });
    if (statuses.includes("Empty - order needed")) {
      buttons.push({
        id: "ordered",
        label: "MARK ORDERED",
        service: "mark_ordered",
      });
    }
    if (statuses.includes("Ordered")) {
      buttons.push({
        id: "refill",
        label: "REFILL BOTTLE",
        service: "mark_refilled",
      });
    }
    return buttons
      .map(
        (btn) =>
          `<button data-service="${btn.service}" data-id="${btn.id}"
             class="${this._armed === btn.id ? "armed" : ""}">${
            this._armed === btn.id ? "TAP AGAIN TO CONFIRM" : btn.label
          }</button>`
      )
      .join("");
  }

  _render() {
    if (!this._config || !this.shadowRoot) return;
    const left = this._bottle("Left");
    const right = this._bottle("Right");
    this.shadowRoot.innerHTML = `
      <style>
        :host { display: block; height: 100%; }
        ha-card { overflow: hidden; height: 100%; }
        .scene {
          position: relative; overflow: hidden; isolation: isolate; line-height: 0; width: 100%;
          aspect-ratio: 1200 / 1840; background: #d8d8d8;
          container-type: inline-size;
        }
        .scene img {
          position: absolute; inset: 0; width: 100%; height: 100%;
          object-fit: cover; display: block;
        }
        .img-error {
          position: absolute; top: 12px; left: 12px; right: 12px;
          display: none; line-height: 1.45; padding: 10px 12px;
          font-family: "DejaVu Sans Mono", ui-monospace, monospace;
          font-size: 13px; color: #7f1d1d; background: rgba(254,226,226,.94);
          border: 1px solid #b91c1c; border-radius: 4px; z-index: 3;
        }
        .scene.broken .img-error { display: block; }
        .scene svg {
          position: absolute; inset: 0; width: 100%; height: 100%;
        }
        .pct {
          font-family: "DejaVu Sans Mono", ui-monospace, monospace;
          font-size: 92px; font-weight: 400; fill: #3f4852;
        }
        .active {
          font-family: "DejaVu Sans Mono", ui-monospace, monospace;
          font-size: 30px; font-weight: 400; fill: #3f4852;
          letter-spacing: 2px;
        }
        .controls {
          position: absolute; left: 0; right: 0; top: 12px; z-index: 1;
          display: flex; justify-content: center; gap: 12px;
          padding: 0 16px; line-height: normal;
        }
        .controls button {
          font-family: "DejaVu Sans Mono", ui-monospace, monospace;
          font-size: clamp(11px, 3.4cqw, 15px); letter-spacing: 1.5px;
          color: #e8f6fa; background: rgba(10, 42, 56, 0.72);
          border: 1.5px solid #38e0ff; border-radius: 4px;
          padding: 10px 18px; cursor: pointer;
        }
        .controls button:active { background: rgba(8, 145, 178, 0.85); }
        .controls button.armed {
          background: rgba(146, 64, 14, 0.88); border-color: #fbbf24;
          color: #fff7e6;
        }
        .info {
          position: absolute; left: 0; right: 0; bottom: 14px; z-index: 3;
          text-align: center; line-height: normal; pointer-events: none;
          font-family: "DejaVu Sans Mono", ui-monospace, monospace;
          font-size: clamp(10px, 2.8cqw, 14px); letter-spacing: 2px;
          color: #33505e; text-shadow: 0 1px 0 rgba(255,255,255,.65);
        }
      </style>
      <ha-card>
        <div class="scene">
          <img src="${left.isActive ? IMAGE_LEFT : IMAGE_RIGHT}" alt=""
               onerror="this.closest('.scene').classList.add('broken')"/>
          <div class="img-error">Image not found: ${this._config.image}<br>
            The bundled bottle artwork failed to load.</div>
          <svg viewBox="0 0 1200 1840" preserveAspectRatio="none">
            <defs>
              <pattern id="hatch-cyan" width="34" height="34" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="34" stroke="#38e0ff" stroke-width="3" opacity="0.75"/></pattern>
              <pattern id="hatch-amber" width="34" height="34" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="34" stroke="#fbbf24" stroke-width="3" opacity="0.8"/></pattern>
              <pattern id="hatch-red" width="34" height="34" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="34" stroke="#f87171" stroke-width="3" opacity="0.85"/></pattern>
              <filter id="glow" x="-120%" y="-120%" width="340%" height="340%">
                <feGaussianBlur stdDeviation="7" result="blur"/>
                <feMerge>
                  <feMergeNode in="blur"/>
                  <feMergeNode in="SourceGraphic"/>
                </feMerge>
              </filter>
            </defs>
            ${this._overlay(left)}
            ${this._overlay(right)}
          </svg>
          <div class="controls">${this._controls(left, right)}</div>
          ${this._infoStrip(left, right)}
        </div>
      </ha-card>`;
    this.shadowRoot.querySelectorAll(".controls button").forEach((btn) => {
      btn.addEventListener("click", () => this._tap(btn));
    });
  }

  _tap(btn) {
    const id = btn.dataset.id;
    if (this._armed !== id) {
      this._armed = id;
      clearTimeout(this._armTimer);
      this._armTimer = setTimeout(() => {
        this._armed = null;
        this._render();
      }, 4000);
      this._render();
      return;
    }
    clearTimeout(this._armTimer);
    this._armed = null;
    this._hass?.callService("gas_bottle_tracker", btn.dataset.service);
    this._render();
  }
}

customElements.define("gas-bottle-card", GasBottleCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "gas-bottle-card",
  name: "Gas Bottles",
  description: "Twin 45kg bottles with dynamic hatched level overlay and on-image controls.",
});
