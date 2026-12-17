# Resilio

[![Tests](https://github.com/tanishka-td/Resilio/actions/workflows/tests.yml/badge.svg)](https://github.com/tanishka-td/Resilio/actions/workflows/tests.yml)

### Ready for what shifts.

[Open the live demo]((https://tanishka-td.github.io/Resilio/))

Resilio is a small interactive project about supply chains and the choices people make when plans change. It brings demand signals, a short forecast, and inventory what-ifs into one visual dashboard.

## Explore

- Browse sales patterns across items and warehouses.
- See a 14-day demand projection for a selected item and location.
- Change demand, delivery delay, or shipment loss.
- Compare the disruption with a response, such as preparing extra stock or expediting delivery.

## Run it on your computer

You’ll need Python 3.10 or newer.

```powershell
python -m pip install -r requirements.txt
python scripts/resilio_api.py
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000). The demo data is included, so there’s no separate download step.

## How it’s built

The dashboard uses HTML, CSS, and JavaScript. Python prepares the data with Pandas and NumPy and fits the Ridge regression model with scikit-learn. The local server serves the dashboard and its Python API.

For GitHub Pages, the build exports the fitted model and selected demo data as JSON. The dashboard uses those files to forecast and simulate in the browser without a Python server. Both modes use the same interface and checked-in synthetic demo dataset.

To preview the Pages build locally, run these commands and open [http://127.0.0.1:8001](http://127.0.0.1:8001). Use a new output directory for each build.

```powershell
python -m scripts.build_pages --output _site
python -m http.server 8001 --directory _site
```

Pull requests build and test the Pages site. After switching the repo's **Settings → Pages → Source** to **GitHub Actions**, a push to `main` runs the deployment. The workflow can also be run manually on `main`.

## A note about the results

This is a learning demo, not a live supply-chain planning system. Recorded sales are used as a demand proxy. Starting stock and planned order size are entered by the user; disruption scenarios are chosen what-ifs, not predictions. The project does not calculate financial costs.

## What’s next

I’d like to add a guided way for people to explore their own data, including CSV, Excel, database, or manual input. That feature isn’t built yet.

Questions, ideas, and kind bug reports are welcome.
