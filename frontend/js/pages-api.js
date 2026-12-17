// Replaces js/api.js only in the generated Pages site. Keep the same API contract.
const ResilioAPI = (() => {
  const dataRoot = new URL('../data/', document.currentScript.src);
  const requests = new Map();
  const dayMs = 24 * 60 * 60 * 1000;

  function read(path) {
    if (!requests.has(path)) {
      requests.set(path, fetch(new URL(path, dataRoot)).then((response) => {
        if (!response.ok) throw new Error(`Demo data could not load (${response.status}).`);
        return response.json();
      }).catch((error) => {
        requests.delete(path);
        throw error;
      }));
    }
    return requests.get(path);
  }

  const catalog = () => read('catalog.json');

  async function pair(sku, warehouse) {
    const { items } = await catalog();
    const index = items.findIndex((item) => item.sku_id === sku && item.warehouse_id === warehouse);
    if (index < 0) throw new Error(`Unknown SKU/warehouse pair: ${sku} at ${warehouse}.`);
    return { ...items[index], ...await read(`pairs/${index}.json`) };
  }

  function forecast(model, item, lastDate, horizon) {
    const history = item.history.history.slice(-14).map((row) => row.units_sold);
    const mean = (days) => history.slice(-days).reduce((sum, value) => sum + value, 0) / days;
    const skuIndex = model.skus.indexOf(item.sku_id);
    const warehouseIndex = model.warehouses.indexOf(item.warehouse_id) + model.skus.length;
    const last = Date.parse(lastDate);
    return Array.from({ length: horizon }, (_, i) => {
      // Work in UTC so local time and daylight saving do not change model inputs.
      const date = new Date(last + (i + 1) * dayMs);
      const dayOfYear = (date - new Date(`${date.getUTCFullYear()}-01-01T00:00:00Z`)) / dayMs + 1;
      const weekday = (date.getUTCDay() + 6) % 7;
      const yearAngle = 2 * Math.PI * dayOfYear / 365.25;
      const weekAngle = 2 * Math.PI * weekday / 7;
      const numeric = [
        ...[1, 2, 3, 7, 14].map((lag) => history.at(-lag)), mean(7), mean(14),
        Math.sin(yearAngle), Math.cos(yearAngle), Math.sin(weekAngle), Math.cos(weekAngle),
      ];
      // The two active one-hot categories contribute their weights directly.
      let total = model.intercept + model.coef[numeric.length + skuIndex] + model.coef[numeric.length + warehouseIndex];
      numeric.forEach((value, index) => {
        total += (value - model.mean[index]) / model.scale[index] * model.coef[index];
      });
      const forecastUnits = Math.max(0, total);
      history.push(forecastUnits);
      return { date: date.toISOString().slice(0, 10), forecast_units: forecastUnits };
    });
  }

  function rollInventory(dailyForecast, options) {
    const arrival = Math.max(1, options.leadTime + options.delay - options.expedite);
    const delivered = options.order * (1 - options.loss);
    let stock = options.opening + options.extra;
    let backorders = 0;
    let shortageDays = 0;
    let totalUnmet = 0;
    let firstShortage = null;
    const daily = dailyForecast.map(({ date, forecast_units }, index) => {
      const received = index + 1 === arrival ? delivered : 0;
      const demand = forecast_units * options.multiplier;
      const available = stock + received;
      const net = options.backorders ? available - demand - backorders : available - demand;
      const unmet = Math.max(0, -net);
      if (unmet > 0) {
        shortageDays += 1;
        totalUnmet += options.backorders ? Math.max(0, demand + backorders - available) : unmet;
        firstShortage ??= date;
      }
      stock = Math.max(0, net);
      backorders = options.backorders ? unmet : 0;
      return { date, forecast_demand_units: demand, received_units: received, ending_stock_units: stock, unmet_demand_units: unmet };
    });
    return {
      summary: {
        shortage_days: shortageDays,
        unmet_demand_units: totalUnmet,
        ending_stock_units: stock,
        first_shortage_date: firstShortage,
        arrival_date: dailyForecast[arrival - 1]?.date ?? null,
        received_units: arrival <= dailyForecast.length ? delivered : 0,
      },
      daily,
    };
  }

  async function simulate(inputs) {
    const { sku_id: sku, warehouse_id: warehouse } = inputs;
    const missing = ['sku_id', 'warehouse_id', 'opening_stock', 'order_units'].filter((key) => !Object.hasOwn(inputs, key));
    if (missing.length) throw new Error(`Required fields missing: ${missing.join(', ')}`);
    if (typeof sku !== 'string' || typeof warehouse !== 'string') throw new Error('sku_id and warehouse_id must be text values.');
    function number(key, fallback, whole = false) {
      const value = Object.hasOwn(inputs, key) ? inputs[key] : fallback;
      if (!Number.isFinite(value) || value < 0 || (whole && !Number.isInteger(value))) {
        throw new Error(whole ? `${key} must be a whole number that is zero or greater.` : `${key} must be a finite, nonnegative number.`);
      }
      return value;
    }
    const opening = number('opening_stock');
    const order = number('order_units');
    const multiplier = number('demand_multiplier', 1);
    const delay = number('delay_days', 0, true);
    const loss = number('shipment_loss_fraction', 0);
    const extra = number('extra_stock_units', 0);
    const expedite = number('expedite_days', 0, true);
    if (loss > 1) throw new Error('shipment_loss_fraction must be between 0 and 1.');
    const [item, model, { health }] = await Promise.all([pair(sku, warehouse), read('model.json'), catalog()]);
    const leadTime = item.lead_time_days;
    const horizon = Math.max(14, leadTime + delay);
    if (horizon > 60) throw new Error('The resulting forecast horizon exceeds the 60-day safety limit.');
    const daily = forecast(model, item, health.data_through, horizon);
    const normal = { opening, order, leadTime, backorders: Boolean(inputs.allow_backorders), multiplier: 1, delay: 0, loss: 0, extra: 0, expedite: 0 };
    const disruption = { ...normal, multiplier, delay, loss };
    return {
      notice: 'Demonstration using a synthetic dataset. Scenarios are user-selected what-if assumptions, not predictions.',
      selection: { sku_id: sku, warehouse_id: warehouse },
      forecast: {
        model: 'Ridge regression, recursively projected', trained_through: health.data_through,
        target: 'Units_Sold (recorded sales used as a demand proxy)', promotions_included: false, daily,
      },
      inputs: {
        starting_stock_units: opening, planned_order_units: order, listed_lead_time_days: leadTime,
        disruption_demand_multiplier: multiplier, disruption_delivery_delay_days: delay,
        disruption_shipment_loss_fraction: loss, response_extra_stock_units: extra, response_expedite_days: expedite,
        inventory_values_source: 'User-entered assumptions; historical inventory and orders are not used.',
      },
      comparisons: {
        normal_conditions: rollInventory(daily, normal),
        selected_disruption: rollInventory(daily, disruption),
        disruption_with_response: rollInventory(daily, { ...disruption, extra, expedite }),
      },
      limitations: [
        'The CSV is synthetic and cannot establish real-world performance.',
        "The CSV's historical inventory and order quantities are excluded because its recorded replenishment is instantaneous.",
        'Costs are not compared because holding and shortage costs are missing from the data.',
        'The model does not predict disruptions; all disruption settings are selected by the user.',
      ],
    };
  }

  return {
    health: async () => (await catalog()).health,
    items: async () => ({ items: (await catalog()).items }),
    overview: async () => (await catalog()).overview,
    presets: async (sku, warehouse) => {
      const { presets, items } = await catalog();
      if (!items.some((item) => item.sku_id === sku && item.warehouse_id === warehouse)) return presets;
      return { ...presets, suggested_stock: (await pair(sku, warehouse)).suggested_stock };
    },
    suggestedStock: async (sku, warehouse) => (await pair(sku, warehouse)).suggested_stock,
    history: async (sku, warehouse) => (await pair(sku, warehouse)).history,
    forecast: async (sku, warehouse, horizon = 14) => {
      if (!Number.isInteger(horizon) || horizon < 1 || horizon > 14) throw new Error('Forecast horizon must be between 1 and 14 days.');
      const [item, model, { health }] = await Promise.all([pair(sku, warehouse), read('model.json'), catalog()]);
      return {
        sku_id: sku, warehouse_id: warehouse, trained_through: health.data_through, lead_time_days: item.lead_time_days,
        forecast: forecast(model, item, health.data_through, horizon), model: 'Recursive Ridge Regression',
        target: 'Recorded sales used as a proxy for demand', promotions_included: false,
      };
    },
    simulate,
  };
})();
