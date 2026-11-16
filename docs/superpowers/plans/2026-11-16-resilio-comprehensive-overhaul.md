# Resilio Comprehensive Overhaul Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transform Resilio into a robust, thoroughly tested, and professionally polished supply-chain resilience simulation dashboard, resolving all architectural flaws, modeling edge cases, and UI/accessibility limitations while preserving its distinctive Swiss/editorial console aesthetic.

**Architecture:** Refactor Python scripts into a reliable, import-safe package structure with datetime-safe model training, flexible lead-time expediting, optional backorder modeling, and dynamic local CORS. Overhaul the vanilla JS/SVG frontend with legible typography, touch-interactive floating chart tooltips, sticky heatmap row headers, scenario presets, and dynamic model metrics.

**Tech Stack:** Python 3.10+ (pandas, numpy, scikit-learn, standard library ThreadingHTTPServer, pytest), HTML5, CSS3, Vanilla JavaScript, Native SVG.

## Global Constraints
- Preserve original visual identity: industrial Swiss console look, ink/paper/orange/green color scheme, monospace data metadata, condensed headers.
- Maintain minimal dependency footprint (keep pure Python + vanilla JS/SVG; do not introduce heavy framework overhead like React, D3, or FastAPI unless strictly required).
- Adhere to the core domain rule: do not use synthetic CSV historical inventory as forward simulation inputs; keep user assumptions transparent.
- All code must run on Windows and cross-platform cleanly.

## Review Focus
1. `train_latest_model` must accept raw DataFrames with string date columns without throwing `AttributeError`.
2. `expedite_days` must allow compressing total lead time down to a safe minimum (1 day), even if disruption delay is zero.
3. Import paths must work from both the project root (`python -m pytest` or `from scripts.simulate_resilience import ...`) and standalone script execution.
4. Chart tooltips must function on touchscreen devices as well as mouse hover without clipped native `<title>` tags.
5. Microscopic typography (< 9px) must be eliminated in favor of legible WCAG-compliant type sizes across all viewports.

---

### Task 1: Python Package Setup and Import Normalization

**Files:**
- Create: `scripts/__init__.py`
- Modify: `scripts/forecast_demand.py`
- Modify: `scripts/simulate_resilience.py`
- Modify: `scripts/resilio_api.py`
- Create: `tests/__init__.py`

**Interfaces:**
- Produces: Safe imports allowing `from scripts.simulate_resilience import ...` or `python scripts/resilio_api.py`.

- [ ] **Step 1: Create `scripts/__init__.py` and `tests/__init__.py`**
- [ ] **Step 2: Update import logic in `scripts/simulate_resilience.py` and `scripts/resilio_api.py`** to support both direct script execution and package imports via fallback (`try: from .forecast_demand import ... except ImportError: from forecast_demand import ...`).
- [ ] **Step 3: Verify import from root directory via `python -c "import scripts.simulate_resilience; import scripts.resilio_api"`**

---

### Task 2: Fix Datetime Coercion and Simulation Logic Bugs

**Files:**
- Modify: `scripts/simulate_resilience.py:20-125`
- Create: `tests/test_simulation.py`

**Interfaces:**
- `train_latest_model(frame: pd.DataFrame) -> tuple[Ridge, OneHotEncoder, StandardScaler, pd.Timestamp]` (ensures internal datetime conversion).
- `simulate(..., expedite_days: int = 0, allow_backorders: bool = False) -> dict`:
  - `arrival_day = max(1, (lead_time_days + delivery_delay_days) - expedite_days)`
  - Backorder accumulation option.

- [ ] **Step 1: Write failing unit test in `tests/test_simulation.py` for raw string dates in `train_latest_model` and expediting normal lead times.**
- [ ] **Step 2: Run test with `pytest tests/test_simulation.py` to confirm failure.**
- [ ] **Step 3: Implement date conversion in `train_latest_model` and update `arrival_day` calculation in `simulate`.**
- [ ] **Step 4: Run test to confirm it passes.**

---

### Task 3: API Hardening, CORS Flexibility, and Presets

**Files:**
- Modify: `scripts/resilio_api.py`
- Create: `tests/test_api.py`

**Interfaces:**
- Regex-based origin validator allowing any `localhost` or `127.0.0.1` port.
- New endpoint: `/api/presets` returning pre-configured scenarios (Port Strike, Demand Surge, Supplier Blackout) with sensible stock heuristics based on item sales.
- `/api/health` enriched with evaluation summary metrics.

- [ ] **Step 1: Write failing tests in `tests/test_api.py` for dynamic localhost CORS origins and `/api/presets`.**
- [ ] **Step 2: Implement dynamic origin validation and preset catalog in `scripts/resilio_api.py`.**
- [ ] **Step 3: Run pytest to verify all API tests pass.**

---

### Task 4: UI & CSS Refactor — Typography, Accessibility & Responsiveness

**Files:**
- Modify: `frontend/css/styles.css`
- Modify: `frontend/index.html`

- [ ] **Step 1: Refactor CSS typography tokens**: Bump 7px/8px labels to 10px-11px, ensure font fallback stack (`Impact, 'Arial Narrow', 'Franklin Gothic Medium', 'Bahnschrift Condensed', sans-serif`), fix hero `<em>` styling.
- [ ] **Step 2: Add sticky column styling** for heatmap row labels on horizontal scroll (`.heatmap-row-label { position: sticky; left: 0; }`).
- [ ] **Step 3: Add visual discontinuity / broken-bar indicator** to bar chart track styling.
- [ ] **Step 4: Ensure accessible focus outlines and `tabindex="-1"` on `<main>`**.

---

### Task 5: Interactive Frontend Overhaul — Touch Tooltips, Presets & Dynamic Metrics

**Files:**
- Modify: `frontend/js/app.js`
- Modify: `frontend/js/api.js`
- Modify: `frontend/index.html`

- [ ] **Step 1: Implement custom floating interactive SVG tooltip** in `app.js` supporting mousemove and touch tap with coordinate clamping.
- [ ] **Step 2: Add Scenario Preset buttons** ("Port Delay", "Demand Surge", "Supply Loss") to automatically populate stock and disruption values.
- [ ] **Step 3: Add "Use Item Suggested Stock" button** that calculates sensible stock ($14 \times$ recent daily mean) so users don't start at a blank screen.
- [ ] **Step 4: Load model evaluation metrics dynamically** from backend health/metadata with graceful fallback to static numbers.

---

### Task 6: End-to-End Verification & Cross-Viewport Quality Checks

**Files:**
- Run automated tests (`pytest`)
- Run server and test with curl / python client
- Inspect frontend layout at desktop, tablet, and mobile widths
